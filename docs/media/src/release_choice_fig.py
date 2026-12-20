# START 정본 채택 근거 그림 (ko · en). 숫자 출처: foothold-lab docs/research/20261129-lineage-8-canon-gamp3s2-m250.md
# 2 절 표 43 · 46 줄 (roll rms · 밀기 3.0 단 생존), 3 절 표 54 줄 (상자 L3 끝 생존), 64 줄 (저속 첫 기준 0.237)
import sys
G='#6b7383'; T='#0e7a6e'; INK='#161c26'; MUT='#4a5566'; BG='#f6f5f1'; BAND='#ebe9e3'
L={'ko':dict(
 title='정본 m20900 (Gamp3s2 m250) 을 고른 근거와 진 칸',
 sub=('비교 판','채택 판','칸마다 비교 판이 다르다'),
 p=[('저속 몸 굴림 각속도 rms','E2b → 채택 판 · 낮을수록 좋음',[('저속',0.312,0.249),('옆',0.382,0.312),('회전',0.331,0.291)],(0.20,0.40),'{:.3f}',('첫 기준 0.237',0.237,0)),
    ('밀기 3.0 단 끝 생존 / 768','s4 → 채택 판 · 높을수록 좋음',[('서기',541,612),('걷기',586,706)],(500,768),'{:d}',None),
    ('상자 L3 끝 생존 / 256','E2b → 채택 판 · 높을수록 좋음 · 진 칸',[('정답 지도',238,175),('복원 지도',244,183)],(150,256),'{:d}',None)],
 src='출처: foothold-lab 계보 8 (20261129-lineage-8-canon-gamp3s2-m250.md) 2 · 3 절'),
'en':dict(
 title='Why m20900 (Gamp3s2 m250) became the release, and the cell it lost',
 sub=('comparison run','adopted run','the comparison differs per panel'),
 p=[('Low-speed body roll rate rms','E2b → adopted · lower is better',[('slow',0.312,0.249),('side',0.382,0.312),('turn',0.331,0.291)],(0.20,0.40),'{:.3f}',('first target 0.237',0.237,0)),
    ('Survival after 3.0-step push / 768','s4 → adopted · higher is better',[('standing',541,612),('walking',586,706)],(500,768),'{:d}',None),
    ('Box L3 survival at end / 256','E2b → adopted · higher is better · lost',[('GT map',238,175),('PRED map',244,183)],(150,256),'{:d}',None)],
 src='Source: foothold-lab lineage 8 (20261129-lineage-8-canon-gamp3s2-m250.md), sections 2 and 3')}
OFF={'ko':(80,155),'en':(130,240)}
def svg(lang):
    d=L[lang]; W=1040; pw=300; gap=40; x0=40; top=96; rowh=50
    o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 340" width="{W}" height="340" role="img" aria-labelledby="rf-title"><title id="rf-title">{d["title"]}</title><rect width="100%" height="100%" fill="{BG}"/>',
       f'<g font-family="Noto Sans KR, sans-serif"><text x="{x0}" y="40" font-size="17" font-weight="700" fill="{INK}">{d["title"]}</text><circle cx="{x0+5}" cy="60" r="5" fill="{BG}" stroke="{G}" stroke-width="2"/><text x="{x0+16}" y="64" font-size="12.5" fill="{MUT}">{d["sub"][0]}</text><circle cx="{x0+OFF[lang][0]}" cy="60" r="6" fill="{T}"/><text x="{x0+OFF[lang][0]+12}" y="64" font-size="12.5" fill="{MUT}">{d["sub"][1]}</text><text x="{x0+OFF[lang][1]}" y="64" font-size="12.5" fill="{MUT}">· {d["sub"][2]}</text>']
    for i,(h,s,rows,(lo,hi),fmt,ref) in enumerate(d['p']):
        px=x0+i*(pw+gap); lab=80; ax0=px+lab; ax1=px+pw-30
        f=lambda v:ax0+(v-lo)/(hi-lo)*(ax1-ax0)
        o.append(f'<text x="{px}" y="{top}" font-size="13.5" font-weight="700" fill="{INK}">{h}</text><text x="{px}" y="{top+18}" font-size="11.5" fill="{MUT}">{s}</text>')
        y0=top+50
        for j,(n,a,b) in enumerate(rows):
            y=y0+j*rowh
            o.append(f'<line x1="{ax0}" y1="{y}" x2="{ax1}" y2="{y}" stroke="{BAND}" stroke-width="10" stroke-linecap="round"/>')
            o.append(f'<text x="{px}" y="{y+4}" font-size="12" fill="{INK}">{n}</text>')
            o.append(f'<line x1="{f(a)}" y1="{y}" x2="{f(b)}" y2="{y}" stroke="{MUT}" stroke-width="2"/>')
            o.append(f'<circle cx="{f(a)}" cy="{y}" r="5" fill="{BG}" stroke="{G}" stroke-width="2"/><circle cx="{f(b)}" cy="{y}" r="6" fill="{T}" stroke="{BG}" stroke-width="2"/>')
            fa,fb=fmt.format(a),fmt.format(b); left=min(f(a),f(b)); right=max(f(a),f(b))
            la,lb=(fa,fb) if f(a)<f(b) else (fb,fa)
            ca,cb=(G,T) if f(a)<f(b) else (T,G)
            o.append(f'<text x="{left}" y="{y-11}" font-size="11" text-anchor="middle" font-family="Geist Mono, monospace" fill="{MUT if ca==G else INK}">{la}</text><text x="{right}" y="{y-11}" font-size="11" text-anchor="middle" font-family="Geist Mono, monospace" fill="{MUT if cb==G else INK}" font-weight="{700 if cb==T else 400}">{lb}</text>')
        if ref:
            rn,rv,rj=ref; y=y0+rj*rowh; xr=f(rv)
            o.append(f'<line x1="{xr}" y1="{y-8}" x2="{xr}" y2="{y+8}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="2,2"/><text x="{xr-8}" y="{y+22}" font-size="10.5" text-anchor="end" fill="{MUT}">{rn}</text>')
        ya=y0+(len(rows)-1)*rowh+36
        o.append(f'<text x="{ax0}" y="{ya}" font-size="10.5" font-family="Geist Mono, monospace" fill="{MUT}">{fmt.format(lo) if fmt!="{:d}" else lo}</text><text x="{ax1}" y="{ya}" font-size="10.5" text-anchor="end" font-family="Geist Mono, monospace" fill="{MUT}">{fmt.format(hi) if fmt!="{:d}" else hi}</text>')
    o.append(f'<text x="{x0}" y="318" font-size="11" fill="{MUT}">{d["src"]}</text></g></svg>')
    return ''.join(o)
for lang in ('ko','en'):
    suf='' if lang=='ko' else '.en'
    open(f'release-choice{suf}.html','w').write('<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Geist+Mono:wght@500&family=Noto+Sans+KR:wght@400;600;700&display=swap" rel="stylesheet"><style>body{margin:0;background:#f6f5f1}svg{display:block}</style></head><body>'+svg(lang)+'</body></html>')
