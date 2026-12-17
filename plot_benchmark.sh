#!/usr/bin/env bash
set -euo pipefail

# ---------------------------------------------------------------------------
# BQC benchmark
# ---------------------------------------------------------------------------

echo "=== plotting bqc rdam3-leiden3 ==="
python benchmark/bqc/plot_benchmark.py \
    1=results/bqc-n1_ti_rdam3-leiden3 \
    2=results/bqc-n2_ti_rdam3-leiden3 \
    3=results/bqc-n3_ti_rdam3-leiden3 \
    4=results/bqc-n4_ti_rdam3-leiden3 \
    5=results/bqc-n5_ti_rdam3-leiden3 \
    6=results/bqc-n6_ti_rdam3-leiden3 \
    -o results/bqc-plots_rdam3-leiden3 \
    --name bqc_rdam3_leiden3
echo

echo "=== plotting bqc delft1-dh2 ==="
python benchmark/bqc/plot_benchmark.py \
    1=results/bqc-n1_ti_delft1-dh2 \
    2=results/bqc-n2_ti_delft1-dh2 \
    3=results/bqc-n3_ti_delft1-dh2 \
    4=results/bqc-n4_ti_delft1-dh2 \
    5=results/bqc-n5_ti_delft1-dh2 \
    6=results/bqc-n6_ti_delft1-dh2 \
    -o results/bqc-plots_delft1-dh2 \
    --name bqc_delft1_dh2
echo

echo "=== plotting bqc rdam2-dh2 ==="
python benchmark/bqc/plot_benchmark.py \
    1=results/bqc-n1_ti_rdam2-dh2 \
    2=results/bqc-n2_ti_rdam2-dh2 \
    3=results/bqc-n3_ti_rdam2-dh2 \
    4=results/bqc-n4_ti_rdam2-dh2 \
    5=results/bqc-n5_ti_rdam2-dh2 \
    6=results/bqc-n6_ti_rdam2-dh2 \
    -o results/bqc-plots_rdam2-dh2 \
    --name bqc_rdam2_dh2
echo

echo "=== plotting bqc ti-150 ==="
python benchmark/bqc/plot_benchmark.py \
    1=results/bqc-n1_ti_150 \
    2=results/bqc-n2_ti_150 \
    3=results/bqc-n3_ti_150 \
    4=results/bqc-n4_ti_150 \
    5=results/bqc-n5_ti_150 \
    6=results/bqc-n6_ti_150 \
    -o results/bqc-plots_ti_150 \
    --name bqc_150km
echo

echo "=== plotting bqc ti-200 ==="
python benchmark/bqc/plot_benchmark.py \
    1=results/bqc-n1_ti_200 \
    2=results/bqc-n2_ti_200 \
    3=results/bqc-n3_ti_200 \
    4=results/bqc-n4_ti_200 \
    5=results/bqc-n5_ti_200 \
    6=results/bqc-n6_ti_200 \
    -o results/bqc-plots_ti_200 \
    --name bqc_200km
echo

# ---------------------------------------------------------------------------
# BQC compile-only benchmark
# ---------------------------------------------------------------------------

echo "=== plotting bqc compilation-only ==="
python benchmark/bqc/plot_benchmark.py \
    1=results/bqc-compile-only-n1 \
    2=results/bqc-compile-only-n2 \
    3=results/bqc-compile-only-n3 \
    4=results/bqc-compile-only-n4 \
    5=results/bqc-compile-only-n5 \
    6=results/bqc-compile-only-n6 \
    -o results/bqc-plots_compile-only --compilation-only
echo

# ---------------------------------------------------------------------------
# BQC-RSP benchmark (remote state preparation instead of teleportation)
# ---------------------------------------------------------------------------

echo "=== plotting bqc-rsp rdam3-leiden3 ==="
python benchmark/bqc-rsp/plot_benchmark.py \
    1=results/bqc-rsp-n1_ti_rdam3-leiden3 \
    2=results/bqc-rsp-n2_ti_rdam3-leiden3 \
    3=results/bqc-rsp-n3_ti_rdam3-leiden3 \
    4=results/bqc-rsp-n4_ti_rdam3-leiden3 \
    5=results/bqc-rsp-n5_ti_rdam3-leiden3 \
    6=results/bqc-rsp-n6_ti_rdam3-leiden3 \
    -o results/bqc-rsp-plots_rdam3-leiden3 \
    --name bqc_rsp_rdam3_leiden3
echo

echo "=== plotting bqc-rsp delft1-dh2 ==="
python benchmark/bqc-rsp/plot_benchmark.py \
    1=results/bqc-rsp-n1_ti_delft1-dh2 \
    2=results/bqc-rsp-n2_ti_delft1-dh2 \
    3=results/bqc-rsp-n3_ti_delft1-dh2 \
    4=results/bqc-rsp-n4_ti_delft1-dh2 \
    5=results/bqc-rsp-n5_ti_delft1-dh2 \
    6=results/bqc-rsp-n6_ti_delft1-dh2 \
    -o results/bqc-rsp-plots_delft1-dh2 \
    --name bqc_rsp_delft1_dh2
echo

echo "=== plotting bqc-rsp rdam2-dh2 ==="
python benchmark/bqc-rsp/plot_benchmark.py \
    1=results/bqc-rsp-n1_ti_rdam2-dh2 \
    2=results/bqc-rsp-n2_ti_rdam2-dh2 \
    3=results/bqc-rsp-n3_ti_rdam2-dh2 \
    4=results/bqc-rsp-n4_ti_rdam2-dh2 \
    5=results/bqc-rsp-n5_ti_rdam2-dh2 \
    6=results/bqc-rsp-n6_ti_rdam2-dh2 \
    -o results/bqc-rsp-plots_rdam2-dh2 \
    --name bqc_rsp_rdam2_dh2
echo

echo "=== plotting bqc-rsp ti-150 ==="
python benchmark/bqc-rsp/plot_benchmark.py \
    1=results/bqc-rsp-n1_ti_150 \
    2=results/bqc-rsp-n2_ti_150 \
    3=results/bqc-rsp-n3_ti_150 \
    4=results/bqc-rsp-n4_ti_150 \
    5=results/bqc-rsp-n5_ti_150 \
    6=results/bqc-rsp-n6_ti_150 \
    -o results/bqc-rsp-plots_ti_150 \
    --name bqc_rsp_150km
echo

echo "=== plotting bqc-rsp ti-200 ==="
python benchmark/bqc-rsp/plot_benchmark.py \
    1=results/bqc-rsp-n1_ti_200 \
    2=results/bqc-rsp-n2_ti_200 \
    3=results/bqc-rsp-n3_ti_200 \
    4=results/bqc-rsp-n4_ti_200 \
    5=results/bqc-rsp-n5_ti_200 \
    6=results/bqc-rsp-n6_ti_200 \
    -o results/bqc-rsp-plots_ti_200 \
    --name bqc_rsp_200km
echo

# ---------------------------------------------------------------------------
# BQC-RSP compile-only benchmark
# ---------------------------------------------------------------------------

echo "=== plotting bqc-rsp compilation-only ==="
python benchmark/bqc-rsp/plot_benchmark.py \
    1=results/bqc-rsp-compile-only-n1 \
    2=results/bqc-rsp-compile-only-n2 \
    3=results/bqc-rsp-compile-only-n3 \
    4=results/bqc-rsp-compile-only-n4 \
    5=results/bqc-rsp-compile-only-n5 \
    6=results/bqc-rsp-compile-only-n6 \
    -o results/bqc-rsp-plots_compile-only --compilation-only
echo

# ---------------------------------------------------------------------------
# GHZ benchmark
# ---------------------------------------------------------------------------

echo "=== plotting ghz rdam3-leiden3 ==="
python benchmark/ghz/plot_benchmark.py \
    3=results/ghz-n3_ti_rdam3-leiden3 \
    4=results/ghz-n4_ti_rdam3-leiden3 \
    5=results/ghz-n5_ti_rdam3-leiden3 \
    6=results/ghz-n6_ti_rdam3-leiden3 \
    7=results/ghz-n7_ti_rdam3-leiden3 \
    -o results/ghz-plots_rdam3-leiden3 \
    --title "rdam3-leiden3"
echo

echo "=== plotting ghz delft1-dh2 ==="
python benchmark/ghz/plot_benchmark.py \
    3=results/ghz-n3_ti_delft1-dh2 \
    4=results/ghz-n4_ti_delft1-dh2 \
    5=results/ghz-n5_ti_delft1-dh2 \
    6=results/ghz-n6_ti_delft1-dh2 \
    7=results/ghz-n7_ti_delft1-dh2 \
    -o results/ghz-plots_delft1-dh2 \
    --title "delft1-dh2"
echo

echo "=== plotting ghz rdam2-dh2 ==="
python benchmark/ghz/plot_benchmark.py \
    3=results/ghz-n3_ti_rdam2-dh2 \
    4=results/ghz-n4_ti_rdam2-dh2 \
    5=results/ghz-n5_ti_rdam2-dh2 \
    6=results/ghz-n6_ti_rdam2-dh2 \
    7=results/ghz-n7_ti_rdam2-dh2 \
    -o results/ghz-plots_rdam2-dh2 \
    --title "rdam2-dh2"
echo

echo "=== plotting ghz ti-150 ==="
python benchmark/ghz/plot_benchmark.py \
    3=results/ghz-n3_ti_150 \
    4=results/ghz-n4_ti_150 \
    5=results/ghz-n5_ti_150 \
    6=results/ghz-n6_ti_150 \
    7=results/ghz-n7_ti_150 \
    -o results/ghz-plots_ti_150 \
    --title "150km"
echo

echo "=== plotting ghz ti-200 ==="
python benchmark/ghz/plot_benchmark.py \
    3=results/ghz-n3_ti_200 \
    4=results/ghz-n4_ti_200 \
    5=results/ghz-n5_ti_200 \
    6=results/ghz-n6_ti_200 \
    7=results/ghz-n7_ti_200 \
    -o results/ghz-plots_ti_200 \
    --title "200km"
echo

# ---------------------------------------------------------------------------
# Rotation benchmark
# ---------------------------------------------------------------------------

echo "=== plotting rotation ti-200 ==="
python benchmark/rotation/plot_benchmark.py \
    1=results/rotation-n1_ti_200 \
    2=results/rotation-n2_ti_200 \
    3=results/rotation-n3_ti_200 \
    4=results/rotation-n4_ti_200 \
    5=results/rotation-n5_ti_200 \
    6=results/rotation-n6_ti_200 \
    7=results/rotation-n7_ti_200 \
    8=results/rotation-n8_ti_200 \
    -o results/rotation-plots_ti_200
echo

echo "=== plotting rotation compile-only ==="
python benchmark/rotation/plot_benchmark.py \
    1=results/rotation-compile-only-n1 \
    2=results/rotation-compile-only-n2 \
    3=results/rotation-compile-only-n3 \
    4=results/rotation-compile-only-n4 \
    5=results/rotation-compile-only-n5 \
    6=results/rotation-compile-only-n6 \
    7=results/rotation-compile-only-n7 \
    8=results/rotation-compile-only-n8 \
    -o results/rotation-plots_compile-only --compilation-only
echo

# ---------------------------------------------------------------------------
# Ping-pong benchmark
# ---------------------------------------------------------------------------

echo "=== plotting ping-pong rdam3-leiden3 ==="
python benchmark/ping-pong/plot_benchmark.py \
    1=results/ping-pong-n1_ti_rdam3-leiden3 \
    2=results/ping-pong-n2_ti_rdam3-leiden3 \
    3=results/ping-pong-n3_ti_rdam3-leiden3 \
    4=results/ping-pong-n4_ti_rdam3-leiden3 \
    5=results/ping-pong-n5_ti_rdam3-leiden3 \
    6=results/ping-pong-n6_ti_rdam3-leiden3 \
    -o results/ping-pong-plots_rdam3-leiden3 \
    --name ping_pong_rdam3_leiden3
echo

echo "=== plotting ping-pong delft1-dh2 ==="
python benchmark/ping-pong/plot_benchmark.py \
    1=results/ping-pong-n1_ti_delft1-dh2 \
    2=results/ping-pong-n2_ti_delft1-dh2 \
    3=results/ping-pong-n3_ti_delft1-dh2 \
    4=results/ping-pong-n4_ti_delft1-dh2 \
    5=results/ping-pong-n5_ti_delft1-dh2 \
    6=results/ping-pong-n6_ti_delft1-dh2 \
    -o results/ping-pong-plots_delft1-dh2 \
    --name ping_pong_delft1_dh2
echo

echo "=== plotting ping-pong rdam2-dh2 ==="
python benchmark/ping-pong/plot_benchmark.py \
    1=results/ping-pong-n1_ti_rdam2-dh2 \
    2=results/ping-pong-n2_ti_rdam2-dh2 \
    3=results/ping-pong-n3_ti_rdam2-dh2 \
    4=results/ping-pong-n4_ti_rdam2-dh2 \
    5=results/ping-pong-n5_ti_rdam2-dh2 \
    6=results/ping-pong-n6_ti_rdam2-dh2 \
    -o results/ping-pong-plots_rdam2-dh2 \
    --name ping_pong_rdam2_dh2
echo

echo "=== plotting ping-pong ti-150 ==="
python benchmark/ping-pong/plot_benchmark.py \
    1=results/ping-pong-n1_ti_150 \
    2=results/ping-pong-n2_ti_150 \
    3=results/ping-pong-n3_ti_150 \
    4=results/ping-pong-n4_ti_150 \
    5=results/ping-pong-n5_ti_150 \
    6=results/ping-pong-n6_ti_150 \
    -o results/ping-pong-plots_ti_150 \
    --name ping_pong_150km
echo

echo "=== plotting ping-pong ti-200 ==="
python benchmark/ping-pong/plot_benchmark.py \
    1=results/ping-pong-n1_ti_200 \
    2=results/ping-pong-n2_ti_200 \
    3=results/ping-pong-n3_ti_200 \
    4=results/ping-pong-n4_ti_200 \
    5=results/ping-pong-n5_ti_200 \
    6=results/ping-pong-n6_ti_200 \
    -o results/ping-pong-plots_ti_200 \
    --name ping_pong_200km
echo

echo "=== plotting ping-pong compile-only ==="
python benchmark/ping-pong/plot_benchmark.py \
    1=results/ping-pong-compile-only-n1 \
    2=results/ping-pong-compile-only-n2 \
    3=results/ping-pong-compile-only-n3 \
    4=results/ping-pong-compile-only-n4 \
    5=results/ping-pong-compile-only-n5 \
    6=results/ping-pong-compile-only-n6 \
    -o results/ping-pong-plots_compile-only --compilation-only
echo
