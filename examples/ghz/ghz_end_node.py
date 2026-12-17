import argparse

from euqalyptus import QoalaProgram
from euqalyptus.operations import Remote
from euqalyptus.types.quantum import Entangle, ScopedQubit
from euqalyptus.operations.control_flow import return_results
from euqalyptus.operations.communication import recv_int
from euqalyptus.operations.branching import if_eq


@QoalaProgram
def ghz_end_node(prev_node: str):
    prev_remote = Remote(prev_node)
    qubit = Entangle(prev_node)

    int_c = recv_int(prev_remote)
    with if_eq(int_c, 1) as (branch_true, branch_false):
        cond_qubit = ScopedQubit(qubit)
        with branch_true:
            cond_qubit.X()
            branch_true.yield_value(cond_qubit)

    meas = cond_qubit.measure()
    return_results(meas)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prev-node", type=str,
                    help="the name of the previous node",
                    default="Bob")
    
    args = parser.parse_args()

    _, end_node_hir_module = ghz_end_node.compile(args.prev_node, singular_comm_ops=True)
    print(str(end_node_hir_module))
