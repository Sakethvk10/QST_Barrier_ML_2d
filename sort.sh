#!/bin/bash

INPUT_DIR="${1:-results/true}"
OUTPUT_ROOT="${2:-results_2d}"
MODE_TAG="${3:-true}"

mkdir -p "$OUTPUT_ROOT"

# Clean up top-level fidelity_history.txt if present
if [[ -f "$INPUT_DIR/fidelity_history.txt" ]]; then
    rm "$INPUT_DIR/fidelity_history.txt"
    echo "Removed fidelity_history.txt from $INPUT_DIR"
fi

# Loop through all .out files inside input directory
for file in "$INPUT_DIR"/*.out; do
    [[ -f "$file" ]] || continue
    filename=$(basename "$file")

    # Extract Nx, Ny, barrier_height, and barrier_width from the filename
    if [[ $filename =~ Nx([0-9]+)_Ny([0-9]+).*barrier_height([0-9]+(\.[0-9]+)?).*barrier_width([0-9]+(\.[0-9]+)?) ]]; then
        Nx="${BASH_REMATCH[1]}"
        Ny="${BASH_REMATCH[2]}"

        # Convert floating point height (e.g., 4.00) to integer format (e.g., 4)
        height_raw="${BASH_REMATCH[3]}"
        height=$(LC_NUMERIC=C printf "%.0f" "$height_raw")

        # Destination path: results_2d/<mode_tag>/<Nx>x<Ny>_lattice/h<height>/
        target_dir="$OUTPUT_ROOT/$MODE_TAG/${Nx}x${Ny}_lattice/h${height}"

        mkdir -p "$target_dir"

        mv "$file" "$target_dir/"
        echo "Moved $filename -> $target_dir/"
    else
        echo "Skipped (no metadata match): $filename" >&2
    fi
done
