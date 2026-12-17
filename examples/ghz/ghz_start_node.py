import argparse

from euqalyptus import QoalaProgram
from euqalyptus.operations import Remote
from euqalyptus.types.classical import Int
from euqalyptus.types.quantum import Entangle
from euqalyptus.operations.control_flow import return_results
from euqalyptus.operations.communication import send_int, send_ints


@QoalaProgram
def ghz_start_node(nex_node: str):
    next_remote = Remote(nex_node)
    q0 = Entangle(nex_node)
    int_m = Int(0)

    send_int(next_remote, int_m)

    final_m = q0.measure()
    return_results(final_m)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--next-node", type=str,
                        help="the name of the next node",
                        default="Bob")

    args = parser.parse_args()

    _, start_node_hir_module = ghz_start_node.compile(args.next_node, singular_comm_ops=True)
    print(str(start_node_hir_module))
