"""撰寫：◆CC 2026-12-25。修正 plate3d.py 台階切深後的重算與尺寸掃描（掃描 2、3 中「頂高 − 外圈高」大於 5 mm 的結果作廢）。
用法：python sweep4.py <清單.json> <輸出.jsonl> <第幾份> <共幾份>；PYPARDISO_MKL_RT 要指到 mkl_rt.3.dll"""
import sys, os, json, time, importlib.util
here = os.path.dirname(os.path.abspath(__file__)); a = sys.argv[1:]; sys.argv[0] = os.path.join(here, 'sweep2.py')
sp_ = importlib.util.spec_from_file_location('s2', sys.argv[0]); S2 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(S2)
for d in json.load(open(a[0]))[int(a[2])::int(a[3])]:
    t = time.time(); d = dict(d); hf, hc = d.pop('hf', 2.0), d.pop('hc', 3.4)
    try:
        r, M, (hs, up) = S2.evaluate(d, hf, hc); m = S2.P.mass(hs, up); r.update(mass_plan=round(m, 1), hf=hf, sec=round(time.time()-t))
        if abs(m-r['mass_g']) > 2.5: r['error'] = '實體重量與平面面積算的不合'
    except Exception as e: r = dict(d, error=repr(e)[:160])
    open(a[1], 'a', encoding='utf-8').write(json.dumps(r, ensure_ascii=False)+'\n'); print(json.dumps(r, ensure_ascii=False), flush=True)
