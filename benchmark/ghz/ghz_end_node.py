import argparse

from euqalyptus import QoalaProgram
from euqalyptus.operations import Remote
from euqalyptus.operations.branching import if_cond
from euqalyptus.operations.communication import recv_int
from euqalyptus.operations.control_flow import return_results
from euqalyptus.types.classical import Int
from euqalyptus.types.quantum import Entangle, ScopedQubit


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
def ghz_end_node(prev_node: str):
    """Last node of a GHZ chain.

    Receives the final teleported qubit from prev (EPR + Pauli frame), then
    Z-measures it as this node's GHZ bit. No further forwarding.
    """
    prev_remote = Remote(prev_node)

    q_main = Entangle(prev_node)
    a_in = recv_int(prev_remote)
    b_in = recv_int(prev_remote)
    q_main = apply_Z_if(q_main, a_in)
    q_main = apply_X_if(q_main, b_in)

    # X-basis measure (H then Z-meas) so the chain's GHZ correlation is read
    # in the dephasing-sensitive basis.
    q_main.H()
    m = q_main.measure()
    return_results(m)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prev-node", type=str, default="Node0")
    args = parser.parse_args()
    _, hir = ghz_end_node.compile(args.prev_node, singular_comm_ops=True)
    print(str(hir))
