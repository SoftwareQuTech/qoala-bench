from euqalyptus import QoalaProgram
from euqalyptus.operations import Remote
from euqalyptus.operations.branching import if_cond
from euqalyptus.operations.communication import recv_int, send_int
from euqalyptus.operations.control_flow import return_results
from euqalyptus.types.classical import Int
from euqalyptus.types.quantum import Entangle, LocalQubit, ScopedQubit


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
def client_pingpong(server: str, n: int):
    """
    Ping-pong teleportation, client side (the original sender).

    A |+> payload is teleported back and forth n times:
      hop 1: client -> server, hop 2: server -> client, hop 3: client -> server, ...
    n=1 is plain teleportation. The payload is |+> (not |0>) so that it is
    sensitive to dephasing while it waits in memory.

    Worst-case ordering: the |+> payload is prepared FIRST, then ALL n EPR
    pairs are generated upfront, and only then do the Bell measurements and
    classical communication run. The payload and every EPR half therefore sit
    in memory decohering during the whole entanglement-generation phase.

    Whichever node holds the payload after the last hop measures it in the
    X basis; if that is the server (odd n) it sends the outcome back, so the
    result is always read out at the client. Expected outcome: 0.
    """
    s = Remote(server)

    # 1) Prepare the |+> payload first (worst case: it decoheres while all
    #    entanglement is generated).
    q = LocalQubit()
    q.H()

    # 2) All EPR pairs upfront (worst case: all n client halves occupy
    #    memory from the start).
    eprs = [Entangle(server) for _ in range(n)]

    # 3) Ping-pong hops. Even hop i (0-based): client is the sender — Bell
    #    measurement of the payload with this hop's EPR half, send (a, b).
    #    Odd hop i: client is the receiver — recv (a, b), apply Z^a X^b to
    #    this hop's EPR half, which becomes the new payload.
    state = q
    for i in range(n):
        if i % 2 == 0:
            state.cnot(eprs[i])
            state.H()
            a = state.measure()
            b = eprs[i].measure()
            send_int(s, a)
            send_int(s, b)
        else:
            a = recv_int(s)
            b = recv_int(s)
            state = apply_Z_if(eprs[i], a)
            state = apply_X_if(state, b)

    # 4) Final X-basis measurement of the payload (H then Z-measure of |+>
    #    gives 0). For odd n the server holds the payload and sends the
    #    outcome back; for even n the client measures it itself.
    if n % 2 == 1:
        out = recv_int(s)
    else:
        state.H()
        out = state.measure()

    return_results(out)
