"""Read only employer-authorized posts from one operator-configured HTTPS API."""
import os,json
from urllib.parse import urlsplit,urlencode,urlunsplit,parse_qsl
from urllib.request import Request, build_opener, HTTPRedirectHandler
from sources import validate_posts
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ValueError("Feed redirects are not accepted.")
def configured(env=None):
    env=os.environ if env is None else env
    return bool(env.get("APPROVED_FEED_URL"))
def fetch_posts(role,authorised,env=None,opener=None):
    env=os.environ if env is None else env
    if not authorised:raise ValueError("Confirm your permission to use the approved source.")
    raw=env.get("APPROVED_FEED_URL","")
    parts=urlsplit(raw)
    if parts.scheme!="https" or not parts.hostname or parts.username or parts.password or parts.fragment:raise ValueError("Configure a trusted HTTPS APPROVED_FEED_URL in .env.")
    query=dict(parse_qsl(parts.query,keep_blank_values=True))
    query.update({"role":role,"country":"US","hours":"24","engagement":"C2C"})
    url=urlunsplit((parts.scheme,parts.netloc,parts.path,urlencode(query),""))
    headers={"Accept":"application/json"}
    token=env.get("APPROVED_FEED_TOKEN","")
    if token:headers["Authorization"]="Bearer "+token
    op=opener or build_opener(NoRedirect())
    try:
        with op.open(Request(url,headers=headers),timeout=15) as response:
            data=response.read(4_000_001)
            if len(data)>4_000_000:raise ValueError("Approved feed exceeds 4 MB response limit.")
    except (OSError,ValueError) as exc:raise ValueError("Approved API could not be read; verify employer endpoint and access.") from exc
    payload=json.loads(data)
    if isinstance(payload,dict):payload=payload.get("posts")
    return [r|{"source":"approved_api"} for r in validate_posts(payload)]
