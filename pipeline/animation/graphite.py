"""Time-driven graphite cutout animation. All coordinates use the source pixels."""
from functools import lru_cache
from math import sin, pi, exp
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parents[2] / 'assets/characters/graphite'
CARRY = {'Stevan':'crossbody', 'Waist':'waist'}
ACTIONS = ['idle','nod','double take','skeptical','laugh','frustration','think','explain']


@lru_cache(2)
def layers(style):
    art = Image.open(ROOT / (style+'.webp')).convert('RGBA')
    alpha = Image.open(ROOT / (style+'.png')).convert('L').filter(ImageFilter.GaussianBlur(.65))
    art.putalpha(alpha)
    waist = style == 'waist'
    neck = 190 if waist else 199
    # Overlap the collar and belt at the two pivots to keep seams covered.
    head = art.crop((420, 20, 610, neck+5))
    ImageDraw.Draw(head).polygon([(0,135),(49,159),(58,190),(0,190)],fill=0)
    ImageDraw.Draw(head).polygon([(190,150),(152,166),(145,190),(190,190)],fill=0)
    chest = art.crop((300, 130, 720, 578))
    ImageDraw.Draw(chest).polygon([(0,0),(420,0),(420,38),(282,38),
                                  (265,neck-133),(190,neck-133),(170,38),(0,38)],fill=0)
    legs = art.crop((300,555,720,1024))
    return head, chest, legs


@lru_cache(2)
def pencil(style):
    # Darkness, diagonal strokes and alternating sweeps determine reveal order.
    gray = np.asarray(Image.open(ROOT/(style+'.webp')).convert('L').crop((300,0,720,1024)))
    y,x = np.indices(gray.shape)
    phase = .60*y/1024 + .10*(1+np.sin(y/21))*x/420 + .17*gray/255
    phase += .03*np.sin((x+y)*.85)
    return Image.fromarray(np.uint8(np.clip(phase,0,1)*255))


def actor(style, action, u, mouth, strength=1, reveal=True):
    head, chest, legs = layers(style)
    head = head.copy()
    waist = style == 'waist'
    draw = ImageDraw.Draw(head)
    if 1.67 < u % 3.21 < 1.81:
        for x,y in ([(96,101),(135,102)] if waist else [(101,108),(139,110)]):
            draw.ellipse((x-9,y-4,x+8,y+4),fill='#d2bda1')
            draw.arc((x-10,y-5,x+9,y+2),0,180,fill='#352c23',width=2)
    if not isinstance(mouth, str):
        from .speech import articulate
        articulate(head, mouth)
        mouth = 'X'
    opening = dict(B=3,C=6,D=9,E=7,F=5,G=3,H=5).get(mouth,0)
    if opening:
        x,y = (117,142) if waist else (119,148)
        w = 5 if mouth in 'EF' else 11
        draw.ellipse((x-w,y-1,x+w,y+opening),fill="#32231f")
        if opening>5 and w>5:
            draw.line((x-6,y+1,x+6,y+1),fill='#ecdbbf',width=2)
    beat = max(0,u-.33) % 3.6
    def pulse(center, width=.2):
        return exp(-((beat-center)/width)**2)
    lean, tilt, lift = {
        'nod': (0, -6*pulse(.43)+3*pulse(.72), 8*pulse(.43)),
        'double take': (3*pulse(.6), 9*pulse(.45)-6*pulse(.86), -5*pulse(.5)),
        'skeptical': (-1, -9*pulse(1,.65), 0),
        'laugh': (2*sin(8*beat), 6+2*sin(16*beat), 5*sin(16*beat)),
        'frustration': (-2, 8*sin(12*beat)*pulse(.9,.55), 6*pulse(1,.65)),
        'think': (1, 7*pulse(1.2,.83), 4*pulse(1.2,.83)),
        'explain': (sin(4*u), 3*sin(5*u), 3*sin(6*u))
    }.get(action,(0,0,0))
    canvas = Image.new('RGBA',(420,1024))
    canvas.alpha_composite(legs,(0,555))
    top = Image.new('RGBA',(420,600))
    top.alpha_composite(chest,(0,130))
    top.alpha_composite(head.rotate(strength*tilt,Image.Resampling.BICUBIC,center=(100,155)),
                        (120,20+round(strength*lift)))
    top = top.rotate(strength*(lean+.45*sin(2*u)),Image.Resampling.BICUBIC,center=(210,555))
    canvas.alpha_composite(top,(0,round(2*strength*sin(3*u))))
    if reveal and u < .62:
        phase = u/.62
        mask = pencil(style).point(lambda p: max(0,min(255,(phase*255-p)*12)))
        canvas.putalpha(ImageChops.multiply(canvas.getchannel('A'),mask))
    return canvas


def composite(image, scene, u, mouth, character, strength):
    style = CARRY[character]
    action = scene['action']
    if action not in ACTIONS:
        action = 'skeptical' if action in ('bill','wallet','balance') else 'explain'
    art = actor(style,action,u,mouth,strength,scene.get('entrance',True))
    w,h = image.size
    scale = h/1024 * (1.42 if scene.get('variant',0)%2 else .86)
    art = art.resize((round(420*scale),round(1024*scale)),Image.Resampling.LANCZOS)
    image.paste(art,((w-art.width)//2,round(.045*h)),art)
    return image
