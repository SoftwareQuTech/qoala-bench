from euqalyptus import QoalaProgram
from euqalyptus.operations import Remote
from euqalyptus.operations.communication import recv_int, send_int
from euqalyptus.operations.control_flow import return_results
from euqalyptus.types.classical import Int
from euqalyptus.types.quantum import Entangle


def bit_xor(a: Int, b: Int) -> Int:
    return a + b - Int(2) * a * b


@QoalaProgram
def client_bqc_streaming(server: str, n: int):
    """
    Streaming BQC client that prepares the server's |+> states with *remote
    state preparation* (RSP) instead of teleportation.

    Teleportation needs, per prepared qubit: a locally prepared data qubit AND
    an EPR half (2 qubits), a Bell measurement (CNOT + H + 2 single-qubit
    measurements) and 2 classical correction bits (a, b) for the server's
    Z^a X^b. RSP collapses all of that into a single EPR half, a single
    X-basis measurement, and a single classical bit -- halving the client's
    qubit budget (n instead of 2*n) and the per-qubit classical traffic.
    """
    s = Remote(server)

    # 1) All EPRs upfront (worst-case: all qubit slots occupied from the start).
    #    Unlike the teleportation variant there is no separately allocated local
    #    data qubit -- the EPR half *is* the resource RSP consumes.
    eprs = [Entangle(server) for _ in range(n)]

    # 2) Remote state preparation of |+> on the server.
    #    Measuring the client's EPR half in the X basis (H then Z-measure)
    #    projects the server's half onto Z^m|+>, where m is the outcome bit.
    #    The server applies Z^m to recover |+>. One qubit, one measurement and
    #    one classical bit per prepared state.
    corrections = []
    for i in range(n):
        eprs[i].H()
        m = eprs[i].measure()
        corrections.append(m)

    # 3) Classical communication in streaming order.
    #
    # Per qubit we now send a single RSP correction bit m_i (vs. two Bell bits
    # for teleportation). The interleaving with the per-qubit measurement angles
    # is otherwise identical to the teleportation variant:
    #
    #   n=1: send m[0],                          recv out
    #   n=2: send m[0], m[1], delta_0=0,
    #         recv s0,                            recv out
    #   n=3: send m[0], m[1], delta_0=0,
    #         recv s0, send m[2], delta_1=0,
    #         recv s1,                            recv out
    #
    # General: send m[0]; if n>=2: send m[1];
    #   for i in 0..n-3: send delta_i, recv s_i, send m[i+2]
    #   if n>=2: send delta_{n-2}, recv s_{n-2}
    #   recv out_raw

    send_int(s, corrections[0])

    ss = []
    if n >= 2:
        send_int(s, corrections[1])

        for i in range(n - 2):
            send_int(s, Int(0))             # delta_i = 0
            ss.append(recv_int(s))          # s_i
            send_int(s, corrections[i + 2])

        send_int(s, Int(0))                 # delta_{n-2} = 0
        ss.append(recv_int(s))              # s_{n-2}

    out_raw = recv_int(s)

    # 4) Pauli frame tracking for a 1D wire.
    #    After the server's Z^m correction it holds exactly |+>, so this MBQC
    #    bookkeeping is identical to the teleportation variant.
    x_key = Int(0)
    z_key = Int(0)
    for s_i in ss:
        new_x = bit_xor(s_i, z_key)
        new_z = x_key
        x_key = new_x
        z_key = new_z

    # n odd  => output qubit measured in X => decrypt with z_key
    # n even => output qubit measured in Z => decrypt with x_key
    if n % 2 == 0:
        out = bit_xor(out_raw, x_key)
    else:
        out = bit_xor(out_raw, z_key)

    return_results(out)
