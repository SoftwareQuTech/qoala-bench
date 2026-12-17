import argparse

from euqalyptus import QoalaProgram
from euqalyptus.operations import Remote
from euqalyptus.operations.communication import send_int
from euqalyptus.operations.control_flow import return_results
from euqalyptus.types.quantum import Entangle, LocalQubit


@QoalaProgram
def ghz_start_node(next_node: str):
    """First node of a GHZ chain.

    Prepares a local |+> qubit (this is where dephasing-sensitivity enters per
    the BQC pattern), entangles it with a second local qubit via CNOT, then
    teleports that second qubit to the next node so the GHZ chain extends.
    The first qubit is kept and X-basis measured (H + Z-meas) so the dephasing
    of |+> shows up in the joint outcome correlation across the chain.
    """
    next_remote = Remote(next_node)

    # 1) GHZ origin: |+> on q_main, Bell-paired with a fresh local |0> q_send.
    q_main = LocalQubit()
    q_main.H()
    q_send = LocalQubit()
    q_main.cnot(q_send)

    # 2) Teleport q_send to the next node (BQC-style Bell measurement).
    epr_half = Entangle(next_node)
    q_send.cnot(epr_half)
    q_send.H()
    a = q_send.measure()
    b = epr_half.measure()
    send_int(next_remote, a)
    send_int(next_remote, b)

    # 3) Keep q_main; X-basis measure (H then Z-measure). After step 1's
    # CNOT, q_main has no further quantum operations, so the optimizer is
    # free to schedule this measurement immediately after the CNOT instead
    # of holding it through the EPR generation -- which would cut q_main's
    # dephasing window from ~link_duration down to gate-scale.
    q_main.H()
    m = q_main.measure()
    return_results(m)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--next-node", type=str, default="Node1")
    args = parser.parse_args()
    _, hir = ghz_start_node.compile(args.next_node, singular_comm_ops=True)
    print(str(hir))
