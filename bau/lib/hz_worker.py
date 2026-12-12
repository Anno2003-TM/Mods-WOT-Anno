# -*- coding: utf-8 -*-
"""Arbeiter fuer den parallelen Skin-Bau (ein Prozess pro CPU-Kern)."""
import os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def init(prior, icondir):
    if icondir: os.environ['HZ_ICONDIR'] = icondir
    import hz_core
    hz_core.PRIOR.clear(); hz_core.PRIOR.update(prior)

def work(job):
    name, nat, folder, hf, base, out = job[:6]
    tf = job[6] if len(job) > 6 else None
    try:
        import hz_core
        return name, hz_core.build_tank(nat, folder, hf, base, out, tf)
    except Exception as e:
        traceback.print_exc()
        return name, 'FEHLER ' + repr(e)[:150]
