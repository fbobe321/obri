import json, urllib.request
def get(u):
    req=urllib.request.Request(u, headers={'User-Agent':'obri-recon/1.0','Accept':'application/json'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode())
out={}
for ds in ['000402','001532','001778']:
    try:
        d=get(f'https://api.dandiarchive.org/api/dandisets/{ds}/')
        dv=d.get('draft_version') or {}
        mostrecent=d.get('most_recent_published_version') or {}
        ver=mostrecent or dv
        out[ds]={'identifier':d.get('identifier'),
                 'name':(ver.get('name') or '')[:140],
                 'size_bytes':ver.get('size'),
                 'asset_count':ver.get('asset_count'),
                 'version':ver.get('version'),
                 'status':ver.get('status')}
        # license from metadata
        try:
            vid=ver.get('version','draft')
            m=get(f'https://api.dandiarchive.org/api/dandisets/{ds}/versions/{vid}/')
            md=m.get('metadata') or {}
            out[ds]['license']=md.get('license')
            out[ds]['access']=[a.get('status') for a in (md.get('access') or [])]
        except Exception as e:
            out[ds]['license_err']=str(e)[:120]
    except Exception as e:
        out[ds]={'error':f"{type(e).__name__}: {str(e)[:160]}"}
print(json.dumps(out,indent=1))
