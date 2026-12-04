import streamlit as st
import pandas as pd
import numpy as np
import sympy as sp
from itertools import combinations

st.set_page_config(
    page_title="Rekomendasi Menu Gizi Anak Kos",
    page_icon="🍛",
    layout="wide"
)

# Custom CSS untuk tampilan kartu yang bersih, modern, dan nyaman dibaca
st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    .food-card {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 14px;
        padding: 1.1rem 1.25rem;
        margin-bottom: 0.85rem;
        backdrop-filter: blur(8px);
    }
    .food-title {
        font-size: 1.1rem;
        font-weight: 700;
        margin-bottom: 0.25rem;
    }
    .food-portion {
        font-size: 0.95rem;
        color: #4ade80;
        font-weight: 600;
        margin-bottom: 0.35rem;
    }
    .food-meta {
        font-size: 0.85rem;
        opacity: 0.85;
    }
    .summary-box {
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 14px;
        padding: 1.2rem;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    return pd.read_csv("menu_warteg_kos.csv")

try:
    df_menu = load_data()
except FileNotFoundError:
    st.error("File `menu_warteg_kos.csv` tidak ditemukan! Pastikan file berada di folder yang sama dengan aplikasi ini.")
    st.stop()

# Konversi berat (gram) menjadi estimasi takaran warteg yang mudah dipahami
PORTION_GUIDE = {
    "nasi": (150.0, "porsi nasi (± 1,5 centong)"),
    "tempe goreng": (50.0, "potong sedang"),
    "tahu goreng": (50.0, "potong sedang"),
    "telur ayam dadar": (60.0, "butir telur"),
    "ayam goreng paha": (100.0, "potong paha"),
    "ikan lele goreng": (100.0, "ekor sedang"),
    "kangkung tumis": (100.0, "porsi sayur")
}

def format_takaran_warteg(menu_name, grams):
    if grams < 5.0:
        return "Sangat sedikit (< 5 g)"
    key = menu_name.strip().lower()
    if key in PORTION_GUIDE:
        unit_g, unit_label = PORTION_GUIDE[key]
        qty = grams / unit_g
        # Bulatkan ke kelipatan 0.5 terdekat agar natural
        qty_rounded = round(qty * 2) / 2
        if qty_rounded < 0.5:
            return f"± {grams:.0f} gram (sekitar 1/4 {unit_label})"
        qty_str = f"{qty_rounded:.1f}".replace(".0", "").replace(".", ",")
        return f"± {qty_str} {unit_label}"
    return f"± {grams:.0f} gram"

# Mesin perhitungan Aljabar Linear (SPL Underdetermined, RREF, & Basis Ruang Null)
def analyze_menu_subset(sub_df, target_b):
    n_vars = len(sub_df)

    A_np = np.array([
        sub_df["calories"].values,
        sub_df["proteins"].values,
        sub_df["carbohydrate"].values
    ], dtype=float)
    b_np = np.array(target_b, dtype=float)
    c_np = sub_df["harga"].values.astype(float)

    A_sp = sp.Matrix([[sp.Rational(str(val)) for val in row] for row in A_np])
    b_sp = sp.Matrix([sp.Rational(str(val)) for val in b_np])
    aug_sp = A_sp.row_join(b_sp)

    rref_mat, pivots = aug_sp.rref()
    rref_np = np.array(rref_mat.tolist(), dtype=float)
    rank_A = A_sp.rank()

    if n_vars in pivots:
        return {
            "status": "INKONSISTEN",
            "A_np": A_np,
            "b_np": b_np,
            "c_np": c_np,
            "rref_np": rref_np,
            "pivots": pivots,
            "rank_A": rank_A
        }

    pivot_cols = [p for p in pivots if p < n_vars]
    free_cols = [j for j in range(n_vars) if j not in pivot_cols]

    xp = np.zeros(n_vars)
    for r_idx, p_col in enumerate(pivot_cols):
        xp[p_col] = rref_np[r_idx, n_vars]

    null_basis = []
    for f_col in free_cols:
        u = np.zeros(n_vars)
        u[f_col] = 1.0
        for r_idx, p_col in enumerate(pivot_cols):
            u[p_col] = -rref_np[r_idx, f_col]
        null_basis.append(u)

    best_x = None
    best_cost = float("inf")
    best_params = None
    valid_count = 0

    if len(free_cols) == 0:
        if np.all(xp >= -1e-7):
            best_x = np.maximum(xp, 0)
            best_cost = float(np.dot(c_np, best_x))
            valid_count = 1
    elif len(free_cols) == 1:
        s_grid = np.linspace(0, 20, 2001)
        X = xp[None, :] + s_grid[:, None] * null_basis[0][None, :]
        valid_mask = np.all(X >= -1e-7, axis=1)
        valid_count = int(np.sum(valid_mask))
        if valid_count > 0:
            X_valid = np.maximum(X[valid_mask], 0)
            costs = X_valid @ c_np
            min_idx = int(np.argmin(costs))
            best_x = X_valid[min_idx]
            best_cost = float(costs[min_idx])
            best_params = (float(s_grid[valid_mask][min_idx]),)
    elif len(free_cols) == 2:
        grid = np.linspace(0, 15, 301)
        S, T = np.meshgrid(grid, grid, indexing="ij")
        X = (
            xp[None, None, :]
            + S[:, :, None] * null_basis[0][None, None, :]
            + T[:, :, None] * null_basis[1][None, None, :]
        )
        valid_mask = np.all(X >= -1e-7, axis=2)
        valid_count = int(np.sum(valid_mask))
        if valid_count > 0:
            X_valid = np.maximum(X[valid_mask], 0)
            costs = X_valid @ c_np
            min_idx = int(np.argmin(costs))
            best_x = X_valid[min_idx]
            best_cost = float(costs[min_idx])
            idx_2d = np.argwhere(valid_mask)[min_idx]
            best_params = (float(grid[idx_2d[0]]), float(grid[idx_2d[1]]))
    else:
        rng = np.random.default_rng(42)
        samples = rng.uniform(0, 10, size=(50000, len(free_cols)))
        X = xp[None, :] + samples @ np.array(null_basis)
        valid_mask = np.all(X >= -1e-7, axis=1)
        valid_count = int(np.sum(valid_mask))
        if valid_count > 0:
            X_valid = np.maximum(X[valid_mask], 0)
            costs = X_valid @ c_np
            min_idx = int(np.argmin(costs))
            best_x = X_valid[min_idx]
            best_cost = float(costs[min_idx])
            best_params = tuple(float(v) for v in samples[valid_mask][min_idx])

    status = "PORSI_NEGATIF" if best_x is None else "VALID"
    return {
        "status": status,
        "A_np": A_np,
        "b_np": b_np,
        "c_np": c_np,
        "rref_np": rref_np,
        "pivots": pivots,
        "pivot_cols": pivot_cols,
        "free_cols": free_cols,
        "rank_A": rank_A,
        "xp": xp,
        "null_basis": null_basis,
        "best_x": best_x,
        "best_cost": best_cost,
        "best_params": best_params,
        "valid_count": valid_count
    }

def render_user_friendly_result(sub_df, res, budget_max, target_b):
    menu_names = [m.strip() for m in sub_df["name"]]

    if res["status"] == "INKONSISTEN":
        st.error("**Target Gizi Tidak Dapat Dicapai dari Kombinasi Menu Ini**")
        st.write(
            "Kombinasi lauk yang dipilih tidak memiliki komposisi nutrisi yang cukup untuk memenuhi target kalori, "
            "protein, dan karbohidrat secara bersamaan. Coba tambahkan variasi sumber karbohidrat (seperti Nasi) "
            "atau sumber protein tinggi (seperti Ayam Goreng / Ikan Lele)."
        )
        return

    if res["status"] == "PORSI_NEGATIF":
        st.error("**Kombinasi Menu Tidak Seimbang untuk Target Ini**")
        st.write(
            "Rasio protein, kalori, dan karbohidrat dari menu yang dipilih tidak bisa menyeimbangkan targetmu "
            "tanpa mengurangi salah satu makanan secara tidak wajar. Coba sesuaikan target gizi atau ganti pilihan lauk."
        )
        return

    best_x = res["best_x"]
    best_cost = res["best_cost"]
    grams = best_x * 100.0
    costs = best_x * res["c_np"]
    cals = best_x * sub_df["calories"].values
    prots = best_x * sub_df["proteins"].values
    carbs = best_x * sub_df["carbohydrate"].values

    # Ringkasan Utama (Budget & Nutrisi)
    selisih_budget = budget_max - best_cost
    col_m1, col_m2, col_m3 = st.columns(3)
    with col_m1:
        st.metric("Estimasi Total Biaya", f"Rp {best_cost:,.0f}")
    with col_m2:
        st.metric("Budget Harian Kamu", f"Rp {budget_max:,.0f}")
    with col_m3:
        if selisih_budget >= 0:
            st.metric("Status Anggaran", "Hemat", delta=f"Sisa Rp {selisih_budget:,.0f}")
        else:
            st.metric("Status Anggaran", "Melebihi Budget", delta=f"-Rp {abs(selisih_budget):,.0f}", delta_color="inverse")

    if selisih_budget >= 0:
        st.success(f"Target gizi harian terpenuhi dengan total biaya **Rp {best_cost:,.0f}** (masih masuk dalam budgetmu!).")
    else:
        st.warning(f"Target gizi terpenuhi, tetapi opsi paling hemat sekalipun membutuhkan **Rp {best_cost:,.0f}** (melebihi budget Rp {budget_max:,.0f}).")

    # Tampilkan Rekomendasi Menu dalam Bentuk Kartu yang Bersih & Manusiawi
    st.markdown("#### 🍽️ Rekomendasi Takaran Menu Hari Ini")
    active_indices = [i for i, g in enumerate(grams) if g >= 1.0]

    cols = st.columns(2)
    for idx_card, i in enumerate(active_indices):
        takaran_str = format_takaran_warteg(menu_names[i], grams[i])
        with cols[idx_card % 2]:
            st.markdown(f"""
            <div class="food-card">
                <div class="food-title">{menu_names[i]}</div>
                <div class="food-portion">{grams[i]:.0f} gram &nbsp;•&nbsp; {takaran_str}</div>
                <div class="food-meta">
                    Biaya: <b>Rp {costs[i]:,.0f}</b> &nbsp;|&nbsp;
                    {cals[i]:.0f} kkal &nbsp;•&nbsp; {prots[i]:.1f}g protein &nbsp;•&nbsp; {carbs[i]:.1f}g karbo
                </div>
            </div>
            """, unsafe_allow_html=True)

    # Tabel Rincian Bersih Tanpa Notasi Rumit
    with st.expander("📋 Lihat Tabel Rincian Nutrisi & Biaya", expanded=False):
        clean_df = pd.DataFrame({
            "Menu Warteg": [menu_names[i] for i in active_indices],
            "Berat (gram)": [grams[i] for i in active_indices],
            "Estimasi Takaran": [format_takaran_warteg(menu_names[i], grams[i]) for i in active_indices],
            "Kalori (kkal)": [cals[i] for i in active_indices],
            "Protein (g)": [prots[i] for i in active_indices],
            "Karbohidrat (g)": [carbs[i] for i in active_indices],
            "Estimasi Harga": [costs[i] for i in active_indices]
        })
        st.dataframe(
            clean_df.style.format({
                "Berat (gram)": "{:.0f} g",
                "Kalori (kkal)": "{:.1f}",
                "Protein (g)": "{:.1f}",
                "Karbohidrat (g)": "{:.1f}",
                "Estimasi Harga": "Rp {:,.0f}"
            }),
            use_container_width=True,
            hide_index=True
        )

def render_math_details_expander(sub_df, res):
    with st.expander("📐 Detail Perhitungan Aljabar Linear", expanded=False):
        n_vars = len(sub_df)
        menu_names = [m.strip() for m in sub_df["name"]]
        st.caption(
            "Catatan satuan: Setiap variabel $x_j$ menyatakan **faktor pengali per 100 gram makanan** "
            "(contoh: $x_1 = 2{,}50$ berarti $2{,}50 \\times 100\\text{ g} = 250\\text{ gram}$)."
        )

        st.markdown("**1. Matriks Koefisien Nutrisi $A$ (per 100g) & Vektor Target $\\mathbf{b}$**")
        mat_df = pd.DataFrame(
            res["A_np"],
            index=["Kalori (kkal)", "Protein (g)", "Karbohidrat (g)"],
            columns=[f"x{i+1} ({name})" for i, name in enumerate(menu_names)]
        )
        mat_df["Target (b)"] = res["b_np"]
        st.dataframe(mat_df.style.format("{:.2f}"), use_container_width=True)

        st.write(f"**Rank Matriks $A$:** {res['rank_A']} dari maksimal {min(3, n_vars)}")

        st.markdown("**2. Hasil Eliminasi Gauss-Jordan (RREF)**")
        rref_cols = [f"x{i+1}" for i in range(n_vars)] + ["Konstanta"]
        rref_df = pd.DataFrame(res["rref_np"], index=["Baris 1", "Baris 2", "Baris 3"], columns=rref_cols)
        st.dataframe(rref_df.style.format("{:.4f}"), use_container_width=True)

        if res["status"] == "INKONSISTEN":
            st.error(r"Status: **Inkonsisten** ($\mathbf{b} \notin \text{Col}(A)$) karena muncul baris nol dengan konstanta tak nol.")
            return

        pivot_cols = res["pivot_cols"]
        free_cols = res["free_cols"]
        param_names = ["s", "t", "u", "v", "w"][:len(free_cols)]

        st.markdown("**3. Solusi Umum Parametrik & Basis Ruang Null**")
        if len(free_cols) == 0:
            st.info(r"Sistem memiliki **solusi tunggal** ($\text{Null}(A) = \{\mathbf{0}\}$).")
        else:
            pivot_desc = ", ".join([f"$x_{{{p+1}}}$ ({menu_names[p]})" for p in pivot_cols])
            free_desc = ", ".join([f"$x_{{{f+1}}} = {param_names[idx]}$ ({menu_names[f]})" for idx, f in enumerate(free_cols)])
            st.markdown(f"- **Variabel Terikat (Pivot):** {pivot_desc}\n- **Variabel Bebas:** {free_desc}")
            eq_str = r"\mathbf{x} = \mathbf{x}_p" + "".join([f" + {param_names[idx]}\\mathbf{{u}}_{{{idx+1}}}" for idx in range(len(free_cols))])
            st.latex(eq_str)

            vec_df = pd.DataFrame(
                {"Solusi Partikular (xp)": res["xp"]},
                index=[f"x{i+1} ({name})" for i, name in enumerate(menu_names)]
            )
            for idx, u_vec in enumerate(res["null_basis"]):
                vec_df[f"Basis Null u{idx+1} ({param_names[idx]})"] = u_vec
            st.dataframe(vec_df.style.format("{:.4f}"), use_container_width=True)

        if res["status"] == "VALID":
            st.markdown("**4. Faktor Pengali Optimal ($x_j$) & Konversi Gram**")
            raw_df = pd.DataFrame({
                "Menu": menu_names,
                "Faktor Pengali (x_j)": res["best_x"],
                "Berat (x_j × 100g)": res["best_x"] * 100.0,
                "Biaya (Rp)": res["best_x"] * res["c_np"]
            })
            st.dataframe(
                raw_df.style.format({
                    "Faktor Pengali (x_j)": "{:.4f}",
                    "Berat (x_j × 100g)": "{:.1f} g",
                    "Biaya (Rp)": "Rp {:,.0f}"
                }),
                use_container_width=True,
                hide_index=True
            )

# Header Utama
st.title("🍛 Kalkulator Menu Gizi Hemat Anak Kos")
st.caption("Masukkan target gizi dan anggaran harianmu — sistem otomatis mencarikan kombinasi menu warteg paling hemat.")

# Sidebar Input
st.sidebar.header("🎯 Target Harian Kamu")
target_kalori = st.sidebar.number_input("Target Kalori (kkal)", min_value=500.0, max_value=4000.0, value=1800.0, step=50.0)
target_protein = st.sidebar.number_input("Target Protein (gram)", min_value=10.0, max_value=250.0, value=75.0, step=5.0)
target_karbo = st.sidebar.number_input("Target Karbohidrat (gram)", min_value=20.0, max_value=600.0, value=220.0, step=10.0)
budget_max = st.sidebar.number_input("Budget Maksimal (Rp)", min_value=5000, max_value=100000, value=25000, step=1000)

with st.sidebar.expander("📋 Daftar Harga & Gizi Warteg", expanded=False):
    st.dataframe(
        df_menu[["name", "calories", "proteins", "carbohydrate", "harga"]].rename(columns={
            "name": "Menu",
            "calories": "Kalori",
            "proteins": "Protein",
            "carbohydrate": "Karbo",
            "harga": "Harga/100g"
        }),
        hide_index=True,
        use_container_width=True
    )

tab_auto, tab_demo = st.tabs([
    "✨ Rekomendasi Menu Otomatis",
    "🧪 Simulasi Pilihan Menu Sendiri"
])

with tab_auto:
    target_b = [target_kalori, target_protein, target_karbo]
    candidates = []

    for comb in combinations(range(len(df_menu)), 5):
        sub = df_menu.iloc[list(comb)].reset_index(drop=True)
        res = analyze_menu_subset(sub, target_b)
        if res["status"] == "VALID":
            candidates.append((res["best_cost"], sub, res))

    if not candidates:
        st.error(
            "Belum ditemukan kombinasi menu warteg yang pas untuk rasio target gizi tersebut. "
            "Coba ubah sedikit target kalori, protein, atau karbohidrat di panel sebelah kiri."
        )
    else:
        candidates.sort(key=lambda item: item[0])

        # Saring kombinasi yang menu aktifnya kembar persis agar setiap opsi menawarkan variasi lauk berbeda
        unique_candidates = []
        seen_signatures = set()
        for cost_val, sub_item, res_item in candidates:
            sig = tuple(sorted(
                (name.strip(), round(x_val * 100.0, 0))
                for name, x_val in zip(sub_item["name"], res_item["best_x"])
                if x_val * 100.0 >= 5.0
            ))
            if sig not in seen_signatures:
                seen_signatures.add(sig)
                unique_candidates.append((cost_val, sub_item, res_item))

        # Pilihan Top 4 Paket Rekomendasi Unik
        pilihan_paket = st.radio(
            "Pilih Opsi Paket Rekomendasi (Variasi Lauk Berbeda):",
            options=range(min(4, len(unique_candidates))),
            format_func=lambda idx: f"Opsi #{idx+1} — Total Rp {unique_candidates[idx][0]:,.0f}",
            horizontal=True
        )

        chosen_cost, chosen_sub, chosen_res = unique_candidates[pilihan_paket]
        render_user_friendly_result(chosen_sub, chosen_res, budget_max, target_b)
        st.divider()
        render_math_details_expander(chosen_sub, chosen_res)

with tab_demo:
    st.info("Pilih 3 sampai 6 menu di bawah ini untuk menguji kombinasi tertentu atau mendemokan kasus matriks di depan dosen.")
    available_names = df_menu["name"].tolist()
    selected_menus = st.multiselect(
        "Pilih Menu Warteg:",
        options=available_names,
        default=available_names[:5]
    )

    if len(selected_menus) < 3:
        st.warning("Pilih minimal **3 menu** terlebih dahulu.")
    else:
        sub_manual = df_menu[df_menu["name"].isin(selected_menus)].copy()
        sub_manual["order"] = sub_manual["name"].apply(lambda x: selected_menus.index(x))
        sub_manual = sub_manual.sort_values("order").drop(columns=["order"]).reset_index(drop=True)

        manual_res = analyze_menu_subset(sub_manual, [target_kalori, target_protein, target_karbo])
        render_user_friendly_result(sub_manual, manual_res, budget_max, [target_kalori, target_protein, target_karbo])
        st.divider()
        render_math_details_expander(sub_manual, manual_res)
