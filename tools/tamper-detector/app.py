"""
app.py — UI Streamlit untuk prototipe deteksi gambar/teks yang ditimpa.
Jalankan:  streamlit run app.py
"""

import io

import streamlit as st
from PIL import Image

from forensics import (
    build_reference_index,
    check_metadata,
    combine_scores,
    compare_with_reference,
    error_level_analysis,
    find_similar,
    noise_inconsistency,
)

REF_FOLDER = "reference_db"

st.set_page_config(page_title="Tamper Detector", layout="wide")
st.title("🔍 Tamper Detector — deteksi gambar/teks yang ditimpa")
st.caption("Prototipe: metadata + ELA + noise + perbandingan dengan gambar referensi")


@st.cache_data
def load_index(folder: str):
    return build_reference_index(folder)


with st.sidebar:
    st.header("Pengaturan")
    ela_quality = st.slider("Kualitas JPEG untuk ELA", 70, 98, 90)
    noise_block = st.select_slider("Ukuran blok noise", [16, 24, 32, 48, 64], value=32)
    max_dist = st.slider("Batas jarak pHash (mirip)", 0, 24, 14)
    if st.button("Muat ulang reference_db"):
        load_index.clear()
    index = load_index(REF_FOLDER)
    st.write(f"📁 {len(index)} gambar di `{REF_FOLDER}/`")

    st.divider()
    manual_ref = st.file_uploader("Atau upload gambar referensi (opsional)", type=["jpg", "jpeg", "png", "webp"])

uploaded = st.file_uploader("Upload gambar yang mau dicek", type=["jpg", "jpeg", "png", "webp"])

if uploaded is None:
    st.info("Upload gambar dulu. Taruh gambar-gambar asli/template di folder `reference_db/` untuk layer perbandingan.")
    st.stop()

raw = uploaded.getvalue()
img = Image.open(io.BytesIO(raw))
img.load()

with st.spinner("Menganalisis..."):
    meta = check_metadata(raw, img)
    ela = error_level_analysis(img, ela_quality)
    noise = noise_inconsistency(img, noise_block)

    ref_result, ref_hits = None, []
    if manual_ref is not None:
        tmp_path = "_manual_ref.png"
        Image.open(manual_ref).convert("RGB").save(tmp_path)
        ref_hits = [{"path": tmp_path, "distance": None}]
    else:
        ref_hits = find_similar(img, index, max_dist)
    if ref_hits:
        ref_result = compare_with_reference(img, ref_hits[0]["path"])

    final = combine_scores(meta, ela, noise, ref_result)

# ---------------------------------------------------------------- hasil
color = "red" if final["score"] >= 0.55 else "orange" if final["score"] >= 0.3 else "green"
st.markdown(f"## :{color}[{final['label']}]")
st.progress(final["score"], text=f"Skor kecurigaan: {final['score']:.2f}")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Metadata", f"{meta['score']:.2f}")
c2.metric("ELA", f"{ela['score']:.2f}")
c3.metric("Noise", f"{noise['score']:.2f}")
c4.metric("Referensi", f"{ref_result['score']:.2f}" if ref_result else "–")

tab_ref, tab_ela, tab_noise, tab_meta = st.tabs(["Perbandingan referensi", "ELA", "Noise", "Metadata"])

with tab_ref:
    if ref_result is None:
        st.write("Tidak ada gambar mirip di `reference_db/`. Layer ini dilewati.")
    else:
        hit = ref_hits[0]
        dist = f" (jarak pHash {hit['distance']})" if hit["distance"] is not None else ""
        st.write(f"Referensi: `{hit['path']}`{dist}")
        a, b = st.columns(2)
        a.image(ref_result["reference"], caption="Referensi", width="stretch")
        b.image(ref_result["annotated"], caption=f"Area berubah: {len(ref_result['boxes'])} kotak",
                width="stretch")
        st.write(f"Proporsi area berubah: {ref_result['changed_ratio']:.2%}")

with tab_ela:
    a, b = st.columns(2)
    a.image(img, caption="Asli", width="stretch")
    b.image(ela["overlay"], caption="ELA heatmap (merah = error level tinggi)", width="stretch")
    st.caption("Area hasil tempelan sering terlihat lebih terang/beda dari sekitarnya. "
               "Tepi tajam dan teks juga bisa terang, jadi bandingkan polanya, jangan cuma warnanya.")

with tab_noise:
    a, b = st.columns(2)
    a.image(img, caption="Asli", width="stretch")
    b.image(noise["overlay"], caption="Blok dengan noise tidak konsisten", width="stretch")

with tab_meta:
    for f in meta["findings"] or ["Tidak ada temuan khusus"]:
        st.write("•", f)
    if meta["exif"]:
        with st.expander("EXIF lengkap"):
            st.json(meta["exif"])
