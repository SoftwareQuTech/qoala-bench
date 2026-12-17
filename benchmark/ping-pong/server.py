from euqalyptus import QoalaProgram
from euqalyptus.operations import Remote
from euqalyptus.operations.branching import if_cond
from euqalyptus.operations.communication import recv_int, send_int
from euqalyptus.types.classical import Int
from euqalyptus.types.quantum import Entangle, ScopedQubit


def apply_Z_if(q, cond_bit: Int):
    """Apply Z iff cond_bit == 1."""
    with if_cond(cond_bit == 1) as (t, f):
        scoped = ScopedQubit(q)
        with t:
            scoped.Z()
            t.yield_value(scoped)
    return scoped


def apply_X_if(q, cond_bit: Int):
    """Apply X iff cond_bit == 1."""
    with if_cond(cond_bit == 1) as (t, f):
        scoped = ScopedQubit(q)
        with t:
            scoped.X()
            t.yield_value(scoped)
    return scoped


@QoalaProgram
def server_pingpong(client: str, n: int):
    """
    Ping-pong teleportation, server side. Mirror of the client: on even hops
    (0-based) it receives the payload (recv (a, b), apply Z^a X^b to this
    hop's EPR half); on odd hops it teleports the payload back (Bell
    measurement with this hop's EPR half, send (a, b)).

    Worst-case ordering: all n EPR pairs are generated upfront, before any
    hop runs. If the payload ends here (odd n), it is measured in the X
    basis and the outcome is sent back to the client.
    """
    c = Remote(client)

    # 1) All EPR pairs upfront (worst case: all n server halves occupy
    #    memory from the start).
    eprs = [Entangle(client) for _ in range(n)]

    # 2) Ping-pong hops (mirror of the client).
    state = None
    for i in range(n):
        if i % 2 == 0:
            a = recv_int(c)
            b = recv_int(c)
            state = apply_Z_if(eprs[i], a)
            state = apply_X_if(state, b)
        else:
            state.cnot(eprs[i])
            state.H()
            a = state.measure()
            b = eprs[i].measure()
            send_int(c, a)
            send_int(c, b)

    # 3) For odd n the payload ends here: X-measure it and send the outcome
    #    back to the client.
    if n % 2 == 1:
        state.H()
        out = state.measure()
        send_int(c, out)
