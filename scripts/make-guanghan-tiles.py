#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""广寒大道的程序化底纹（2026-11-26）

plate.png  铜版墨：1600×900 整幅一张，四角各长一片交叉排线（104° 与 14° 两把刀互压），中腹留黑。
           ⛔ 不做全屏碎屑（会看成下雪），⛔ 不做 1024 平铺砖（会露出重复的团）。
           ⛔ 不放彩色雾（暗底上会发脏），⛔ 不放十字星（四向芒＋亮核）。
⛔ 量测格网不做位图：等距十字砖走内联 SVG（--gh-reseau / --gh-reseau-c），
   平铺才能保证 1px 线在任意 DPR 下都硬，位图放大必糊。

一张 RGBA，亮度直接烘进 alpha，CSS 里不再调 opacity。
用法：python3 scripts/make-guanghan-tiles.py [输出目录]
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

PLATE_W, PLATE_H = 1600, 900
PLATE_ALPHA = 236               # 0–255，排线不透明度
INK = (247, 243, 234)


def _hatch(xx, yy, angle, spacing, width, phase=0.0):
    """一组平行细线：角度、线距、线宽，返回 0–1 的场。"""
    th = np.deg2rad(angle)
    u = xx * np.cos(th) + yy * np.sin(th) + phase
    d = np.abs((u % spacing) - spacing / 2.0)
    return np.clip(((width / 2.0 + .55) - d) / 1.2, 0, 1)


def make_plate(path, seed=11):
    """四角铜版排线：两种角度互压出「交错」，中腹留黑。"""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:PLATE_H, 0:PLATE_W]

    # 干刻的断续：低频噪决定哪几段线被刮掉
    low = rng.random((PLATE_H // 8, PLATE_W // 8))
    low = np.array(Image.fromarray((low * 255).astype(np.uint8)).resize((PLATE_W, PLATE_H), Image.BICUBIC)) / 255.0
    keep = (low > .36)
    gain = .80 + np.clip((low - .3) / .5, 0, 1) * .35

    corners = [(0, 0), (PLATE_W, 0), (0, PLATE_H), (PLATE_W, PLATE_H)]
    masks = []
    for i, (cx, cy) in enumerate(corners):
        sigma = 200 if i % 2 == 0 else 168
        masks.append(np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * sigma ** 2))))

    # 每个角主副两把刀角度互换，才有「交错」而不是同一块网纹
    ink = np.zeros((PLATE_H, PLATE_W))
    for i, (cx, cy) in enumerate(corners):
        main_a, sub_a = (104, 14) if i % 2 == 0 else (14, 104)
        h1 = _hatch(xx, yy, main_a, 9.5 + i * .5, 1.7, phase=i * 5.3)
        h2 = _hatch(xx, yy, sub_a, 13.5 + i * .4, 1.3, phase=i * 7.9 + 2)
        ink = np.maximum(ink, masks[i] ** 2.0 * (h1 + .45 * h2) * gain)
    ink = ink * np.where(keep, 1.0, .40)

    # 角的极外缘再压一层实墨，页面边框才收得住
    edge = np.zeros((PLATE_H, PLATE_W))
    for cx, cy in corners:
        edge = np.maximum(edge, np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 70 ** 2))))
    ink = np.clip(ink + edge * .45, 0, 1)
    ink = np.clip((ink - .10) / .90, 0, 1) ** .92

    alpha = (ink * PLATE_ALPHA).astype(np.uint8)
    rgb = np.zeros((PLATE_H, PLATE_W, 3), np.uint8)
    rgb[..., 0], rgb[..., 1], rgb[..., 2] = INK
    Image.fromarray(np.dstack([rgb, alpha]), 'RGBA').save(path, optimize=True)
    return float((alpha > 0).mean())



def _blur(a, sx, sy=None):
    """FFT 高斯低通（可各向异性：sx≠sy 就把折皱拉长）。"""
    sy = sx if sy is None else sy
    f = np.fft.rfft2(a)
    ky = np.fft.fftfreq(a.shape[0])[:, None]
    kx = np.fft.rfftfreq(a.shape[1])[None, :]
    g = np.exp(-2 * np.pi ** 2 * ((kx * sx) ** 2 + (ky * sy) ** 2))
    return np.fft.irfft2(f * g, s=a.shape)


def make_foil(path, w=780, h=980, tint=(1.0, 1.0, 1.0), seed=23, angle=-3.5):
    """多层隔热材料（MLI）：镀铝聚酰亚胺薄膜，折皱＋撕边。

    结构：三层高斯噪声相加当高度场 → 求法线 → 左上主光的高光 + 环境遮蔽 → 银灰金属。
    tint 传 (1,.78,.55) 即铜色版（金箔 Kapton）。⛔ 不做全屏铺贴，只做一块实物。
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    # 折皱沿 104° 拉长：一条条长刀口，不是棉花团
    r1 = _blur(rng.normal(0, 1, (h, w)), 96, 26)
    r2 = _blur(rng.normal(0, 1, (h, w)), 34, 9)
    r3 = _blur(rng.normal(0, 1, (h, w)), 6, 2.0)
    height = r1 / (r1.std() + 1e-6) * .72 + r2 / (r2.std() + 1e-6) * .20 + r3 / (r3.std() + 1e-6) * .08
    gy, gx = np.gradient(height)
    k = 5.2
    nx, ny, nz = -gx * k, -gy * k, np.ones_like(height)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln

    Lx, Ly, Lz = -.52, -.62, .58
    Ln = np.sqrt(Lx * Lx + Ly * Ly + Lz * Lz)
    Lx, Ly, Lz = Lx / Ln, Ly / Ln, Lz / Ln
    ndl = np.clip(nx * Lx + ny * Ly + nz * Lz, 0, 1)
    Hx, Hy, Hz = Lx, Ly, Lz + 1.0
    Hn = np.sqrt(Hx * Hx + Hy * Hy + Hz * Hz)
    ndh = np.clip(nx * Hx / Hn + ny * Hy / Hn + nz * Hz / Hn, 0, 1)
    spec = ndh ** 60
    # 折痕脊线：梯度大的地方再收一道细高光（金属箔的「刀口亮线」）
    ridge = np.clip((np.abs(gx) + np.abs(gy)) * 3.2, 0, 1) ** .8
    ao = np.clip(.30 + .70 * (height - height.min()) / (height.max() - height.min() + 1e-6), 0, 1)

    lum = (0.50 + 0.32 * ndl) * (0.55 + 0.45 * ao) + 0.70 * spec + 0.22 * ridge * ndh
    lum = np.clip((lum - 0.40) * 2.0 + 0.40, 0, 1.25)

    # 绗缝：MLI 是被缝成一床「被子」的，斜向缝线 + 针脚点
    seam_u = (xx * .80 + yy * .60)
    seam_d = np.abs(((seam_u + 74) % 148) - 74)
    seam_line = np.clip((2.0 - seam_d) / 2.0, 0, 1) ** 1.4
    seam_dot = np.clip(1 - np.abs(((seam_u % 148) - 74) / 1.6), 0, 1) ** 8 * \
               np.clip(1 - np.abs(((seam_u * .60 - yy * .80) % 26) - 13) / 1.4, 0, 1)
    lum = lum * (1 - .38 * seam_line) + .22 * seam_line + .45 * seam_dot
    base = np.array([236, 241, 247], np.float32) * np.array(tint, np.float32)
    rgb = np.clip(base[None, None, :] * lum[..., None], 0, 255)

    # 撕边：四边各由低频波决定，边缘 10px 内羽化
    def edge_noise(n, amp, phase):
        t = np.linspace(0, 1, n)
        return (np.sin(t * 7 + phase) * .55 + np.sin(t * 17 + phase * 2.3) * .28 + np.sin(t * 31 + phase * 3.1) * .17) * amp
    left = 26 + edge_noise(h, 16, .4)
    right = w - 26 + edge_noise(h, 18, 2.1)
    top = 24 + edge_noise(w, 14, 1.2)
    bot = h - 26 + edge_noise(w, 15, 3.4)
    mask = ((xx > left[:, None]) & (xx < right[:, None]) & (yy > top[None, :]) & (yy < bot[None, :]))
    m = mask.astype(np.float32)
    m = np.minimum(m, np.clip((xx - left[:, None]) / 12, 0, 1) * np.clip((right[:, None] - xx) / 12, 0, 1) *
                   np.clip((yy - top[None, :]) / 12, 0, 1) * np.clip((bot[None, :] - yy) / 12, 0, 1))
    alpha = np.clip(m, 0, 1) * 242

    # 整体微旋，折皱方向与页面 104° 排线错开
    img = Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), 'RGBA')
    img = img.rotate(angle, resample=Image.BICUBIC, expand=True)
    img.save(path, optimize=True)
    return float(img.getchannel('A').point(lambda v: 255 if v > 8 else 0).histogram()[255] / (img.width * img.height))

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'textures', 'guanghan-ave')
    os.makedirs(out, exist_ok=True)
    cov = make_foil(os.path.join(out, 'foil-silver.png'))
    print('foil-silver.png 覆盖面 %.3f' % cov)
    cov = make_foil(os.path.join(out, 'foil-copper.png'), tint=(1.0, .80, .58), seed=23)
    print('foil-copper.png 覆盖面 %.3f' % cov)
    cov = make_plate(os.path.join(out, 'plate.png'))
    print('plate.png 落墨面积 %.3f → %s' % (cov, out))


if __name__ == '__main__':
    main()
