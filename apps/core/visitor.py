"""The visitor's address: exact for the records (orders, applications, account activity), as a key for the limits on
forms and sign-ins."""
import ipaddress


def _valid(value):
    try:
        ip = ipaddress.ip_address((value or "").strip())
    except ValueError:
        return None
    return str(getattr(ip, "ipv4_mapped", None) or ip)


def client_ip(request):
    """Cloudflare stands in front of our host, names the visitor in CF-Connecting-IP and turns away requests that bring
    this header themselves. The first X-Forwarded-For entry is whatever the sender wrote: with it anybody could dodge a
    limit or leave a false address in the records, so it is never used. Without Cloudflare the last entry counts, the one
    our own host added. None when nothing is a valid address."""
    meta = request.META
    return (_valid(meta.get("HTTP_CF_CONNECTING_IP")) or _valid(meta.get("HTTP_X_FORWARDED_FOR", "").rsplit(",", 1)[-1])
            or _valid(meta.get("REMOTE_ADDR")))


def network(ip):
    """What a limit counts an address by: itself, for IPv6 the /64 network that belongs to one connection."""
    ip = ip or "unknown"
    return str(ipaddress.ip_network(f"{ip}/64", strict=False)) if ":" in ip else ip


def limit_key(request):
    return network(client_ip(request))
