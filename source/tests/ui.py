# lays the page's own HTML and CSS over a drawn picture, without a browser: python3 ui.py out W H shot state
import sys,re,io; from weasyprint import HTML,CSS; from PIL import Image; import os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from paths import SITE,SHOTS,work; from pathlib import Path
out,W,H,shot,state=sys.argv[1:6]; W,H=int(W),int(H); base=SITE+'/'
h=open(base+'index.html').read(); h=re.sub(r'<script.*?</script>|<noscript>.*?</noscript>|<link rel="(?:modulepreload|preload|icon)[^>]*>','',h,flags=re.S)
h=h.replace('<img id="still" src="view.jpg"','<img id="still" src="%s"'%Path(SHOTS,shot+'.png').as_uri()).replace('<canvas id="view"','<div id="view"').replace('</canvas>','</div>').replace('100dvh','%dpx'%H)
words={'desk':['Walk with W A S D or the arrow keys, Shift to run','Drag to look around, or click once to look with the mouse'],'touch':['Left thumb walks, right thumb looks around'],'above':['Drag to turn, pinch to come closer','Tap a place to stand there']}
cls='ready'; hint=''
if state=='load': cls=''; h=h.replace('Fetching the island</p>','Fetching the island, 4.2 of 11.2 MB</p>')
else: hint=''.join(f'<p>{w}</p>' for w in words[state]); h=h.replace('<div id="hint"></div>',f'<div id="hint" class="on">{hint}</div>')
if state=='above': cls+=' above'; h=h.replace('From above</span>','Back to the ground</span>').replace('<h1 id="title" class="on">','<h1 id="title">')
h=h.replace('<body>',f'<body class="{cls}">')
css=f'@page{{size:{W}px {H}px;margin:0}} html,body{{width:{W}px;height:{H}px}} .ready #still{{opacity:1!important}} #line{{transform:scaleX(.37)!important}} #needle{{transform:rotate(-58deg)}}'
if state=='touch': css+='#stick{opacity:1;left:40px;top:%dpx}'%(H-260)
pdf=HTML(string=h,base_url=base).write_pdf(stylesheets=[CSS(string=css)]); open(work('ui.pdf'),'wb').write(pdf)
import pypdfium2 as P; d=P.PdfDocument(work('ui.pdf')); print(out,'pages',len(d)); d[0].render(scale=96/72*1.5).to_pil().convert('RGB').save(f'{SHOTS}/{out}.png')
