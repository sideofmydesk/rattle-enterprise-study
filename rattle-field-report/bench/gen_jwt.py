"""gen_jwt.py OUT NEED HAVE AUDS — an accepted input whose policy requires NEED scopes, whose claims grant
HAVE scopes (the required ones last), and whose policy allows AUDS audiences (the claimed one last)."""
import sys
out, need, have, auds = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
req = [f"svc/scope:{i:06d}" for i in range(need)]
grant = [f"svc/other:{i:06d}" for i in range(have - need)] + req
aud = [f"aud-{i:06d}" for i in range(auds)]
p = f"now=1700000000 iss=https://idp.example aud={','.join(aud)} scope={','.join(req)}"
c = f"exp=1700000600 nbf=1699999000 iss=https://idp.example aud={aud[-1]} scope={','.join(grant)}"
open(out, "wb").write((p + "\n" + c + "\n").encode())
