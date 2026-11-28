import json, traceback
out={}
# 1) Try CAVEclient on public datastack WITHOUT a token
try:
    from caveclient import CAVEclient
    out['caveclient_import']='ok'
    try:
        cl = CAVEclient('minnie65_public')
        out['client_init']='ok'
        # info service is often public/unauth
        try:
            info = cl.info.get_datastack_info()
            out['datastack_info_keys']=sorted(list(info.keys()))[:20]
            out['viewer_resolution']=info.get('viewer_resolution')
            out['description_snippet']=(info.get('description') or '')[:200]
        except Exception as e:
            out['datastack_info_error']=f"{type(e).__name__}: {str(e)[:200]}"
        # materialization: list tables (needs auth token usually)
        try:
            tabs = cl.materialize.get_tables()
            out['materialize_tables_count']=len(tabs)
            out['materialize_tables_sample']=[t for t in tabs if 'coreg' in t.lower() or 'nucleus' in t.lower() or 'func' in t.lower()][:15]
        except Exception as e:
            out['materialize_tables_error']=f"{type(e).__name__}: {str(e)[:250]}"
    except Exception as e:
        out['client_init_error']=f"{type(e).__name__}: {str(e)[:250]}"
except Exception as e:
    out['caveclient_import_error']=f"{type(e).__name__}: {str(e)[:250]}"
print(json.dumps(out,indent=1))
