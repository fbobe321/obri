"""EXP-FLY08d -- Drive the pre-committed looming VPNs through the Shiu LIF connectome model.
Bounded reproduction (n_run=2), reuses the EXP-FLY02 run_exp pattern. Output spikes parquet."""
import os, sys, time, resource, numpy as np
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),"..",".."))
SHIU=os.path.join(ROOT,"external","shiu"); RES=os.path.join(ROOT,"results","fly")
sys.path.insert(0,SHIU); os.chdir(SHIU)
def main():
    import pandas as pd
    from model import default_params as params, run_exp
    vpn=[int(x) for x in np.load("/tmp/vpn_ids.npy")]
    n_run=int(sys.argv[1]) if len(sys.argv)>1 else 2
    params=dict(params); params["n_run"]=n_run
    exp=f"loomVPN_bounded_n{n_run}"
    config={"path_res":RES,
            "path_comp":os.path.join(SHIU,"2023_03_23_completeness_630_final.csv"),
            "path_con":os.path.join(SHIU,"2023_03_23_connectivity_630_final.parquet"),
            "n_proc":1}
    print(f"EXP-FLY08d loom-VPN drive: {len(vpn)} neurons (LPLC2+LC4+LC6), n_run={n_run}, r_poi={params['r_poi']}, t_run={params['t_run']}")
    t0=time.time()
    run_exp(exp_name=exp, neu_exc=vpn, params=params, force_overwrite=True, **config)
    dt=time.time()-t0; gb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6
    df=pd.read_parquet(os.path.join(RES,f"{exp}.parquet"))
    print(f"[result] wall={dt:.1f}s ({dt/n_run:.1f}/trial) mem={gb:.2f}GB spikes={len(df):,} neurons_fired={df['flywire_id'].nunique():,}")
    print("cols",list(df.columns),"status=completed")
if __name__=="__main__": main()
