import argparse

from euqalyptus import QoalaProgram
from euqalyptus.operations import Remote
from euqalyptus.types.classical import Int, ScopedVar
from euqalyptus.types.quantum import Entangle, ScopedQubit
from euqalyptus.operations.control_flow import return_results
from euqalyptus.operations.communication import send_int, recv_int
from euqalyptus.operations.branching import (
    if_cond,
    if_eq,
)

@QoalaProgram
def ghz_middle_node(prev_node: str, next_node: str):
    prev_remote = Remote(prev_node)
    next_remote = Remote(next_node)
    q0 = Entangle(prev_node)
    q1 = Entangle(next_node)
    q0.cnot(q1)

    int_c = recv_int(prev_remote)

    with if_eq(int_c, 1) as (branch_true, branch_false):
        scoped_q0 = ScopedQubit(q0)
        with branch_true:
            scoped_q0.X()
            branch_true.yield_value(scoped_q0)
    
    int_m = q1.measure()
    int_next_c = Int(0)

    with if_cond(int_m != int_c) as (branch_true, branch_false):
        scoped_next_c = ScopedVar(int_next_c)
        with branch_true:
            tmp = scoped_next_c + 1
            scoped_next_c.assign(tmp)
            branch_true.yield_value(scoped_next_c)
    
    send_int(next_remote, scoped_next_c)

    meas = q0.measure()
    return_results(meas)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prev-node", type=str,
                        help="the name of the previous node",
                        default="Alice")
    parser.add_argument("--next-node", type=str,
                        help="the name of the next node",
                        default="Charlie")
    
    args = parser.parse_args()

    _, middle_node_hir_module = ghz_middle_node.compile(args.prev_node, args.next_node, singular_comm_ops=True)
    print(str(middle_node_hir_module))
