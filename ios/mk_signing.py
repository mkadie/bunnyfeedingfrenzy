# Create an App Store distribution certificate + App Store provisioning profile
# via the App Store Connect API, for headless (CI) signing.  IDs come from env
# (BFF_ASC_KEY_ID / BFF_ASC_ISSUER_ID); the .p8 stays on the Mac.
import jwt, time, requests, os, base64, json, sys
KEY_ID=os.environ.get("BFF_ASC_KEY_ID","KJ3CY7HWBX")
ISSUER=os.environ.get("BFF_ASC_ISSUER_ID","b5ca160b-9f6e-47be-b908-c8fae1b77a1d")
BID="com.kadie.bunnyfeedingfrenzy"
key=open(os.path.expanduser("~/.appstoreconnect/private_keys/AuthKey_%s.p8" % KEY_ID)).read()
def tok():
    return jwt.encode({"iss":ISSUER,"iat":int(time.time()),"exp":int(time.time())+900,"aud":"appstoreconnect-v1"},key,algorithm="ES256",headers={"kid":KEY_ID,"typ":"JWT"})
def H(): return {"Authorization":"Bearer "+tok(),"Content-Type":"application/json"}
base="https://api.appstoreconnect.apple.com/v1"
d=os.path.expanduser("~/build/signing")

# 0) Revoke any existing iOS Distribution certs first.  Their private keys lived
#    only on the (now torn-down) build Mac and are useless, and Apple caps the
#    number of distribution certs -- without this, repeated fresh-Mac rebuilds
#    eventually fail with a cert-limit error.  Safe: already-uploaded/processed
#    builds stay valid; revoking only blocks FUTURE signing with the old cert.
for c in requests.get(base+"/certificates?limit=200",headers=H()).json().get("data",[]):
    if c["attributes"].get("certificateType")=="IOS_DISTRIBUTION":
        requests.delete(base+"/certificates/"+c["id"],headers=H())
        print("revoked stale dist cert",c["id"],c["attributes"].get("name"))

# 1) distribution certificate from our CSR
csr=open(d+"/dist.csr").read()
r=requests.post(base+"/certificates",headers=H(),json={"data":{"type":"certificates","attributes":{"certificateType":"IOS_DISTRIBUTION","csrContent":csr}}})
if r.status_code not in (200,201): print("CERT-ERR",r.status_code,r.text[:400]); sys.exit(1)
cert=r.json()["data"]; cert_id=cert["id"]
open(d+"/dist.cer","wb").write(base64.b64decode(cert["attributes"]["certificateContent"]))
print("CERT_ID",cert_id,cert["attributes"]["name"])

# 2) ensure Bundle ID resource
r=requests.get(base+"/bundleIds?filter[identifier]="+BID,headers=H())
data=r.json().get("data",[])
if data: bid_id=data[0]["id"]; print("BUNDLEID exists",bid_id)
else:
    r=requests.post(base+"/bundleIds",headers=H(),json={"data":{"type":"bundleIds","attributes":{"identifier":BID,"name":"Bunny Feeding Frenzy","platform":"IOS"}}})
    if r.status_code not in (200,201): print("BID-ERR",r.status_code,r.text[:400]); sys.exit(1)
    bid_id=r.json()["data"]["id"]; print("BUNDLEID created",bid_id)

# 3) App Store provisioning profile
pname="BFF AppStore "+str(int(time.time()))
r=requests.post(base+"/profiles",headers=H(),json={"data":{"type":"profiles","attributes":{"name":pname,"profileType":"IOS_APP_STORE"},"relationships":{"bundleId":{"data":{"type":"bundleIds","id":bid_id}},"certificates":{"data":[{"type":"certificates","id":cert_id}]}}}})
if r.status_code not in (200,201): print("PROFILE-ERR",r.status_code,r.text[:400]); sys.exit(1)
p=r.json()["data"]
open(d+"/profile.mobileprovision","wb").write(base64.b64decode(p["attributes"]["profileContent"]))
print("PROFILE_NAME",p["attributes"]["name"])
print("PROFILE_UUID",p["attributes"]["uuid"])

# Emit an env file the driver script can source (profile name + cert id).
with open(os.path.expanduser("~/build/signing/signing_env.sh"), "w") as f:
    f.write('export BFF_PROFILE_NAME="%s"\n' % p["attributes"]["name"])
    f.write('export BFF_CERT_ID="%s"\n' % cert_id)
