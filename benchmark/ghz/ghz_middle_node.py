import argparse

from euqalyptus import QoalaProgram
from euqalyptus.operations import Remote
from euqalyptus.operations.branching import if_cond
from euqalyptus.operations.communication import recv_int, send_int
from euqalyptus.operations.control_flow import return_results
from euqalyptus.types.classical import Int
from euqalyptus.types.quantum import Entangle, LocalQubit, ScopedQubit


def apply_Z_if(q, cond_bit: Int):
    """Apply Z iff cond_bit == 1 (BQC-style Pauli-frame correction)."""
    with if_cond(cond_bit == 1) as (t, _):
        scoped = ScopedQubit(q)
        with t:
            scoped.Z()
            t.yield_value(scoped)
    return scoped


def apply_X_if(q, cond_bit: Int):
    """Apply X iff cond_bit == 1 (BQC-style Pauli-frame correction)."""
    with if_cond(cond_bit == 1) as (t, _):
        scoped = ScopedQubit(q)
        with t:
            scoped.X()
            t.yield_value(scoped)
    return scoped


@QoalaProgram
def ghz_middle_node(prev_node: str, next_node: str):
    """Intermediate node of a GHZ chain.

    Owns a long-lived local |+> qubit (q_local), prepared *before* either
    Entangle call so that under the unoptimized schedule it sits in
    superposition through both EPR generations and accumulates the full t2
    dephasing budget. After receiving the teleported chain bit from prev,
    a CNOT(q_local, q_recv) splices q_local into the chain; q_recv is then
    teleported forward to next, and q_local is X-basis measured as this
    node's reported GHZ bit. An optimizer that can see "no quantum ops on
    q_local between its preparation and the CNOT" is free to defer the
    LocalQubit+H, which is exactly where the t2 win would show up.
    """
    prev_remote = Remote(prev_node)
    next_remote = Remote(next_node)

    # 1) Local |+> *first*, before any Entangle generation.
    q_local = LocalQubit()
    q_local.H()

    # 2) Receive the teleported chain bit from prev.
    q_recv = Entangle(prev_node)
    a_in = recv_int(prev_remote)
    b_in = recv_int(prev_remote)
    q_recv = apply_Z_if(q_recv, a_in)
    q_recv = apply_X_if(q_recv, b_in)

    # 3) Splice the local |+> into the chain.
    q_local.cnot(q_recv)

    # 4) Teleport q_recv to the next node (Bell measurement on q_recv+epr).
    epr_half = Entangle(next_node)
    q_recv.cnot(epr_half)
    q_recv.H()
    a_out = q_recv.measure()
    b_out = epr_half.measure()
    send_int(next_remote, a_out)
    send_int(next_remote, b_out)

    # 5) X-basis measure q_local as this node's GHZ bit.
    q_local.H()
    m = q_local.measure()
    return_results(m)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prev-node", type=str, default="Node0")
    parser.add_argument("--next-node", type=str, default="Node2")
    args = parser.parse_args()
    _, hir = ghz_middle_node.compile(
        args.prev_node, args.next_node, singular_comm_ops=True
    )
    print(str(hir))
