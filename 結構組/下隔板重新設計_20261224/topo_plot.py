"""撰寫：◆CC 2026-12-24。畫拓樸高度圖。用法：python topo_plot.py <資料夾>"""
import sys, glob, os, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['font.family'] = ['Microsoft JhengHei']; fs = sorted(glob.glob(os.path.join(sys.argv[1], 'topo_*.npz')), key=lambda f: int(os.path.basename(f)[5:].split('g')[0])); fig, ax = plt.subplots(1, len(fs), figsize=(5*len(fs), 5), squeeze=False)
for a, f in zip(ax[0], fs):
    H = np.load(f)['H']; q = np.block([[H[::-1, ::-1], H[::-1]], [H[:, ::-1], H]]); im = a.imshow(q.T, origin='lower', extent=(-75, 75, -75, 75), cmap='viridis', vmin=0, vmax=9); a.set_title(os.path.basename(f)[5:-4]); a.set_xlabel('沿兩槽連線 mm')
fig.colorbar(im, ax=ax[0].tolist(), label='厚度 mm'); fig.savefig(os.path.join(sys.argv[1], '拓樸厚度圖.png'), dpi=90)
