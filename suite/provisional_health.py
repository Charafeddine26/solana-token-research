"""Connection and subscription evidence on the original receipt clock."""


def transport_health(markers, traffic, cutoff, telemetry_age):
    """Token silence never supplies evidence of a transport failure."""
    known = [row for row in markers if row['received']<=cutoff]
    lifecycle = next((row for row in reversed(known) if row['state']!='pong'),None)
    if lifecycle and lifecycle['state'] in ('disconnected','closed'):
        return lifecycle['state']
    opened = lifecycle['received'] if lifecycle else float('-inf')
    pongs = [row['received'] for row in known if row['state']=='pong' and row['received']>=opened]
    if pongs and cutoff-max(pongs)<=telemetry_age:
        return 'healthy'
    if pongs:
        return 'heartbeat_stale'
    messages = [stamp for stamp in traffic if opened<=stamp<=cutoff]
    if messages and cutoff-max(messages)<=telemetry_age:
        return 'recent_traffic'
    return 'telemetry_unavailable'


def subscription_health(ack, end, rejected, markers, cutoff):
    if rejected is not None and rejected<=cutoff:
        return 'rejected'
    if end is not None and end<=cutoff:
        return 'ended'
    if ack is None or ack>cutoff:
        return 'awaiting_ack'
    if any(ack<row['received']<=cutoff and row['state'] in ('disconnected','closed','connected') for row in markers):
        return 'needs_ack'
    return 'acknowledged'
