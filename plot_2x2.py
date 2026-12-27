import glob
import os
import re
import sys
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

######################## Plotting Setup ####################################
plt.rc("text", usetex=False)
plt.rc("font", family="serif")
mpl.rcParams["xtick.direction"] = "in"
mpl.rcParams["ytick.direction"] = "in"
mpl.rcParams["xtick.top"] = True
mpl.rcParams["ytick.right"] = True

txt_size = 15
label_size = 16
cell_txt_size = 11


def extract_file_data(filename):
    """Extracts Nx, Ny, and converged fidelity from a .out or text file."""
    if not os.path.isfile(filename):
        return None, None, None

    nx, ny, fidelity = None, None, None

    try:
        with open(filename, "r") as f:
            for line in f:
                # Extract Nx and Ny
                grid_match = re.search(r"Nx\s*=\s*(\d+)\s+Ny\s*=\s*(\d+)", line)
                if grid_match:
                    nx, ny = int(grid_match.group(1)), int(grid_match.group(2))

                # Extract Converged fidelity (handles both 'fidelity' and 'fidelity_QST')
                fid_match = re.search(
                    r"Converged\s+fidelity(?:_QST)?\s*=\s*([0-9.eE+-]+)", line
                )
                if fid_match:
                    try:
                        fidelity = float(fid_match.group(1))
                    except ValueError:
                        pass

                if nx is not None and ny is not None and fidelity is not None:
                    break
    except Exception as e:
        print(f"[WARN] Error reading {filename}: {e}")
        return None, None, None

    return nx, ny, fidelity


def parse_folder_or_filename(name):
    """Extracts barrier height ('h') and width ('w') from names like 'h10w2' or

    'barrier_height1.00_barrier_width1'.
    """
    match_long = re.search(
        r"barrier_height(-?\d+\.?\d*)_barrier_width(-?\d+\.?\d*)", name
    )
    if match_long:
        return float(match_long.group(1)), float(match_long.group(2))

    match_short = re.search(r"h(-?\d+\.?\d*)w(-?\d+\.?\d*)", name)
    if match_short:
        return float(match_short.group(1)), float(match_short.group(2))

    return None, None


def plot_fidelities_2d(target_nx, target_ny, mode="true", base_dir="results_2d"):
    """Creates fidelity maps for specified target Nx and Ny dimensions and folder mode ('true' or experimental tag)."""
    grid_configs = [(target_nx, target_ny)]

    fig, axs = plt.subplots(
        1, 1, figsize=(8, 7), constrained_layout=True, squeeze=False
    )
    axs = axs.flatten()

    pcm_list = []

    for idx, (nx, ny) in enumerate(grid_configs):
        ax = axs[idx]

        # Look in results_2d/<mode>/<nx>x<ny>_lattice/
        lattice_folder = os.path.join(base_dir, mode, f"{nx}x{ny}_lattice")

        candidate_files = glob.glob(
            os.path.join(lattice_folder, "**", "*.out"), recursive=True
        ) + glob.glob(
            os.path.join(lattice_folder, "**", "*.txt"), recursive=True
        )

        # Fallback if files were placed directly under results_2d/<mode>/
        if not candidate_files:
            alt_folder = os.path.join(base_dir, mode)
            candidate_files = glob.glob(
                os.path.join(alt_folder, "**", "*.out"), recursive=True
            ) + glob.glob(
                os.path.join(alt_folder, "**", "*.txt"), recursive=True
            )

        candidate_files = sorted(list(set(candidate_files)))

        print(
            f"[INFO] Mode='{mode}', Nx={nx}, Ny={ny}: found {len(candidate_files)} candidate files."
        )

        heights_all, widths_all, data = set(), set(), []

        for fname in candidate_files:
            h_val, w_val = parse_folder_or_filename(os.path.basename(fname))
            if h_val is None or w_val is None:
                parent_dir = os.path.basename(os.path.dirname(fname))
                h_val_p, w_val_p = parse_folder_or_filename(parent_dir)
                h_val = h_val if h_val is not None else h_val_p
                w_val = w_val if w_val is not None else w_val_p

            file_nx, file_ny, fidelity = extract_file_data(fname)

            if file_nx is None or file_ny is None:
                fn_match = re.search(
                    r"Nx_?(\d+)_?Ny_?(\d+)", os.path.basename(fname)
                )
                if fn_match:
                    file_nx = int(fn_match.group(1))
                    file_ny = int(fn_match.group(2))

            if file_nx is not None and file_ny is not None:
                if file_nx != nx or file_ny != ny:
                    continue

            if fidelity is not None and h_val is not None and w_val is not None:
                heights_all.add(h_val)
                widths_all.add(w_val)
                data.append((h_val, w_val, fidelity))

        if not data:
            print(f"[WARN] No matching data found for mode='{mode}', Nx={nx}, Ny={ny}.")
            if mode != "true":
                out_filename = f"fidelity_map_{mode}_Nx{nx}_Ny{ny}.pdf"
            else:
                out_filename = f"fidelity_map_Nx{nx}_Ny{ny}.pdf"
            plt.savefig(out_filename, dpi=300, format="pdf")
            plt.close()
            return

        unique_heights = np.sort(list(heights_all))
        unique_widths = np.sort(list(widths_all))

        if len(unique_heights) == 1:
            unique_heights = np.array(
                [unique_heights[0] - 0.5, unique_heights[0] + 0.5]
            )
        if len(unique_widths) == 1:
            # Explicit bin edges for a single column so it spans the full width
            w0 = unique_widths[0]
            w_edges = np.array([w0 - 0.5, w0 + 0.5])
            w_centers = np.array([w0])
        else:
            dw = (unique_widths[-1] - unique_widths[0]) / (len(unique_widths) - 1)
            w_edges = np.linspace(
                unique_widths[0] - dw / 2, unique_widths[-1] + dw / 2, len(unique_widths) + 1
            )
            w_centers = unique_widths

        dh = (unique_heights[-1] - unique_heights[0]) / max(len(unique_heights) - 1, 1)
        h_edges = np.linspace(
            unique_heights[0] - dh / 2, unique_heights[-1] + dh / 2, len(unique_heights) + 1
        )
        h_centers = unique_heights

        F = np.full((len(h_centers), len(w_centers)), np.nan)
        for h, w, f in data:
            i = np.abs(h_centers - h).argmin()
            j = np.abs(w_centers - w).argmin()
            F[i, j] = f

        W_edges, H_edges = np.meshgrid(w_edges, h_edges)
        pcm = ax.pcolormesh(
            W_edges,
            H_edges,
            F,
            shading="flat",
            cmap="viridis",
            vmin=0.5,
            vmax=1.0,
            edgecolors="white",
            linewidth=1.5,
        )
        pcm_list.append(pcm)

        # Center text inside each stretched cell
        cmap = plt.get_cmap("viridis")
        norm = mpl.colors.Normalize(vmin=0.5, vmax=1.0)
        for i, h_val in enumerate(h_centers):
            for j, w_val in enumerate(w_centers):
                val = F[i, j]
                if np.isnan(val):
                    continue
                r, g, b, _ = cmap(norm(val))
                luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
                text_color = "black" if luminance > 0.55 else "white"
                ax.text(
                    w_val,
                    h_val,
                    f"{val:.3f}",
                    ha="center",
                    va="center",
                    fontsize=cell_txt_size,
                    color=text_color,
                )

        # Lock limits to the exact outer edges so there is no blank whitespace
        ax.set_xlim(w_edges[0], w_edges[-1])
        ax.set_ylim(h_edges[0], h_edges[-1])

        # Place ticks strictly at the actual integer centers (e.g., just '1' on x-axis)
        ax.set_xticks(w_centers)
        ax.set_yticks(h_centers)
        ax.set_xlabel(r"${\rm Barrier\ width}\ (w)$", fontsize=label_size)
        ax.set_ylabel(r"${\rm Barrier\ height}\ (h)$", fontsize=label_size)
        ax.tick_params(axis="both", which="major", labelsize=txt_size)

        for spine in ["top", "right", "bottom", "left"]:
            ax.spines[spine].set_visible(False)

    if pcm_list:
        cbar = fig.colorbar(
            pcm_list[-1],
            ax=axs,
            location="right",
            fraction=0.046,
            pad=0.04,
        )
        cbar.set_label(
            r"${\rm Converged\ fidelity}_{\rm QST}$", fontsize=label_size
        )
        cbar.ax.tick_params(labelsize=txt_size)

    if mode != "true":
        out_filename = f"fidelity_map_{mode}_Nx{target_nx}_Ny{target_ny}.pdf"
    else:
        out_filename = f"fidelity_map_Nx{target_nx}_Ny{target_ny}.pdf"
    plt.savefig(out_filename, dpi=300, format="pdf")
    plt.close()
    print(f"[INFO] Successfully saved plot to {out_filename}")


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        target_nx = int(sys.argv[1])
        target_ny = int(sys.argv[2])
        mode = sys.argv[3] if len(sys.argv) >= 4 else "true"
    else:
        try:
            target_nx = int(input("Enter Nx: "))
            target_ny = int(input("Enter Ny: "))
            mode_in = input("Enter folder mode ('true' or experimental tag) [true]: ").strip()
            mode = mode_in if mode_in else "true"
        except ValueError:
            print("[ERROR] Please enter valid integer values for Nx and Ny.")
            sys.exit(1)

    plot_fidelities_2d(target_nx, target_ny, mode=mode)
