#!/bin/bash

OUTPUT_ROOT="${1:-results_2d}"
MODE_TAG="${2:-true}"
shift 2 || true

# Remaining arguments are source directories (default: results_2d/exp and results_2d/true)
if [ "$#" -eq 0 ]; then
    INPUT_DIRS=("$OUTPUT_ROOT/exp" "$OUTPUT_ROOT/true")
else
    INPUT_DIRS=("$@")
fi

mkdir -p "$OUTPUT_ROOT/$MODE_TAG"

extract_fidelity() {
    local file="$1"
    # Extract the number after "Converged fidelity(_QST)? ="
    grep -oE 'Converged[[:space:]]+fidelity(_QST)?[[:space:]]*=[[:space:]]*[0-9.eE+-]+' "$file" \
        | head -n 1 \
        | grep -oE '[0-9.eE+-]+$'
}

for in_dir in "${INPUT_DIRS[@]}"; do
    [[ -d "$in_dir" ]] || { echo "Skipping missing dir: $in_dir" >&2; continue; }

    # Find all .out files recursively so it works on both results/<tag>/ and results_2d/<tag>/
    while IFS= read -r -d '' file; do
        filename=$(basename "$file")

        if [[ $filename =~ Nx([0-9]+)_Ny([0-9]+).*barrier_height([0-9]+(\.[0-9]+)?).*barrier_width([0-9]+(\.[0-9]+)?) ]]; then
            Nx="${BASH_REMATCH[1]}"
            Ny="${BASH_REMATCH[2]}"
            height_raw="${BASH_REMATCH[3]}"
            height=$(LC_NUMERIC=C printf "%.0f" "$height_raw")
            width="${BASH_REMATCH[5]}"

            target_dir="$OUTPUT_ROOT/$MODE_TAG/${Nx}x${Ny}_lattice/h${height}"
            mkdir -p "$target_dir"

            # Match existing file for the same (Nx, Ny, h, w) regardless of seed/prefix
            existing_file=$(find "$target_dir" -maxdepth 1 -type f -name "*Nx${Nx}_Ny${Ny}*barrier_height${height_raw}*barrier_width${width}*.out" | head -n 1)

            new_fid=$(extract_fidelity "$file")
            if [[ -z "$new_fid" ]]; then
                echo "Skipped (no fidelity found): $filename" >&2
                continue
            fi

            if [[ -n "$existing_file" && -f "$existing_file" ]]; then
                old_fid=$(extract_fidelity "$existing_file")
                if awk -v n="$new_fid" -v o="${old_fid:-0}" 'BEGIN { exit !(n+0 > o+0) }'; then
                    rm -f "$existing_file"
                    cp "$file" "$target_dir/$filename"
                    echo "Replaced ($old_fid -> $new_fid): $filename -> $target_dir/"
                fi
            else
                cp "$file" "$target_dir/$filename"
                echo "Copied ($new_fid): $filename -> $target_dir/"
            fi
        else
            echo "Skipped (no metadata match): $filename" >&2
        fi
    done < <(find "$in_dir" -type f -name "*.out" -print0)
done