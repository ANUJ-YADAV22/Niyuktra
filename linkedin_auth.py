"""Optional authorized LinkedIn connection test; no password collection or post scraping."""
import os, secrets, time, json
from urllib.parse import urlencode
from urllib.request import urlopen, Request

AUTH="https://www.linkedin.com/oauth/v2/authorization"
TOKEN="https://www.linkedin.com/oauth/v2/accessToken"
USERINFO="https://api.linkedin.com/v2/userinfo"
class LinkedInAuth:
    def __init__(self):
        self.pending={}
    def configured(self):
        return bool(os.getenv("LINKEDIN_CLIENT_ID") and os.getenv("LINKEDIN_CLIENT_SECRET") and os.getenv("LINKEDIN_REDIRECT_URI"))
    def begin(self):
        if not self.configured():raise ValueError("LinkedIn OAuth is not configured. Supply your approved app settings in .env.")
        state=secrets.token_urlsafe(32)
        now=time.monotonic();self.pending={s:t for s,t in self.pending.items() if now-t<600}
        self.pending[state]=now
        url=AUTH+"?"+urlencode({"response_type":"code","client_id":os.environ["LINKEDIN_CLIENT_ID"],"redirect_uri":os.environ["LINKEDIN_REDIRECT_URI"],"state":state,"scope":"openid profile"})
        return url,state
    def finish(self,code,state,cookie):
        if not state or not cookie or not secrets.compare_digest(state,cookie):raise ValueError("OAuth state verification failed.")
        started=self.pending.pop(state,None)
        if started is None or time.monotonic()-started>600:raise ValueError("OAuth request expired or already used.")
        if not code:raise ValueError("Authorization declined or code missing.")
        payload=urlencode({"grant_type":"authorization_code","code":code,"redirect_uri":os.environ["LINKEDIN_REDIRECT_URI"],"client_id":os.environ["LINKEDIN_CLIENT_ID"],"client_secret":os.environ["LINKEDIN_CLIENT_SECRET"]}).encode()
        with urlopen(Request(TOKEN,data=payload,headers={"Content-Type":"application/x-www-form-urlencoded"}),timeout=15) as r:token=json.load(r)["access_token"]
        with urlopen(Request(USERINFO,headers={"Authorization":"Bearer "+token}),timeout=15) as r:profile=json.load(r)
        if not profile.get("sub"):raise ValueError("LinkedIn did not return a member identifier.")
        # Discard access token: connection test is not a post-search permission.
        return bool(profile["sub"])
