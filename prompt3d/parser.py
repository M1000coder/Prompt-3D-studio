"""French/English one-sentence prompt -> editable procedural 3D scene."""
from __future__ import annotations
import hashlib, math, re, unicodedata
from typing import Any
from .geometry import bounds, triangle_count

COLORS={
"red":(0.85,0.12,0.16),"rouge":(0.85,0.12,0.16),"blue":(0.08,0.35,0.95),"bleu":(0.08,0.35,0.95),
"green":(0.08,0.72,0.32),"vert":(0.08,0.72,0.32),"yellow":(1.0,0.78,0.08),"jaune":(1.0,0.78,0.08),
"orange":(1.0,0.45,0.08),"purple":(0.55,0.2,0.9),"violet":(0.55,0.2,0.9),"pink":(1.0,0.45,0.72),"rose":(1.0,0.45,0.72),
"black":(0.05,0.05,0.07),"noir":(0.05,0.05,0.07),"white":(0.96,0.96,0.94),"blanc":(0.96,0.96,0.94),
"gray":(0.55,0.58,0.62),"grey":(0.55,0.58,0.62),"gris":(0.55,0.58,0.62),
"gold":(1.0,0.72,0.18),"dore":(1.0,0.72,0.18),"silver":(0.78,0.82,0.88),"argente":(0.78,0.82,0.88),
"brown":(0.45,0.25,0.12),"marron":(0.45,0.25,0.12),"cyan":(0.0,0.85,0.95),"turquoise":(0.0,0.8,0.75),
"beige":(0.85,0.72,0.55),"cream":(0.98,0.9,0.72),"creme":(0.98,0.9,0.72)}
NUMBERS={"one":1,"un":1,"une":1,"two":2,"deux":2,"three":3,"trois":3,"four":4,"quatre":4,"five":5,"cinq":5,"six":6,"seven":7,"sept":7,"eight":8,"huit":8,"nine":9,"neuf":9,"ten":10,"dix":10}
ALIASES={
"robot":["robot"],"house":["house","maison","cottage","cabane"],"castle":["castle","chateau","forteresse"],
"tree":["tree","arbre","sapin","pine"],"car":["car","voiture","automobile"],"rocket":["rocket","fusee"],
"chair":["chair","chaise","fauteuil"],"table":["table","bureau","desk"],"lamp":["lamp","lampe"],
"snowman":["snowman","bonhomme de neige"],"dog":["dog","chien"],"cat":["cat","chat"],
"bridge":["bridge","pont"],"boat":["boat","bateau","ship","navire"],"plane":["plane","avion","airplane"],
"person":["person","people","personnage","character","human","humain","hero","heros","warrior","guerrier","knight","chevalier"],
"dragon":["dragon"],"tower":["tower","tour","building","immeuble","skyscraper","gratte-ciel"],
"mountain":["mountain","montagne"],"flower":["flower","fleur"],"mushroom":["mushroom","champignon"],
"sword":["sword","epee"],"crown":["crown","couronne"],"heart":["heart","coeur"],"planet":["planet","planete","saturn","saturne"],
"island":["island","ile"],"box":["box","cube","boite"],"sphere":["sphere","ball","boule","ballon"],
"cylinder":["cylinder","cylindre","column","colonne"],"cone":["cone"],"torus":["torus","donut","anneau","ring"],
"pyramid":["pyramid","pyramide"],"capsule":["capsule"],"star":["star","etoile"],"vase":["vase"],
"city":["city","ville"],"forest":["forest","foret"],"park":["park","parc","garden","jardin"],
"lighthouse":["lighthouse","phare"],"windmill":["windmill","moulin"],"ferris":["ferris wheel","grande roue","manège","manege"],
"balloon":["hot air balloon","montgolfiere","montgolfière"],"train":["train","locomotive"],"helicopter":["helicopter","helicoptere","hélicoptère"],
"bicycle":["bicycle","bike","velo","vélo"],"tent":["tent","tente"],"igloo":["igloo"],"cactus":["cactus"],"palm":["palm tree","palmier"],
"fountain":["fountain","fontaine"],"sofa":["sofa","canape","canapé"],"bed":["bed","lit"],"bookshelf":["bookshelf","bibliotheque","bibliothèque"],
"guitar":["guitar","guitare"],"spaceship":["spaceship","vaisseau spatial","ufo","ovni"],"submarine":["submarine","sous-marin"],
"gear":["gear","engrenage"],"terrain":["terrain","landscape","paysage","hill","colline"],"arch":["arch","arche","arc"],
"helix":["helix","spirale","spiral","dna","adn"],"crystal":["crystal cluster","cristaux"],"volcano":["volcano","volcan"]}

def norm(s:str)->str:
    s=unicodedata.normalize("NFKD",s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))

class Builder:
    def __init__(self,prompt):
        self.prompt=prompt; self.text=norm(prompt); self.objects=[]; self.style=self._style()
    def _style(self):
        t=self.text
        return {"neon":any(w in t for w in ["neon","glow","lumineux","brillant"]),
                "gold":any(w in t for w in ["gold","dore","golden"]),
                "glass":any(w in t for w in ["glass","verre","transparent","crystal","cristal"]),
                "wood":any(w in t for w in ["wood","bois","wooden"]),
                "metal":any(w in t for w in ["metal","metallic","chrome","acier","steel"]),
                "pastel":any(w in t for w in ["pastel","doux","soft"]),"lowpoly":any(w in t for w in ["low poly","low-poly","lowpoly"]),
                "realistic":any(w in t for w in ["realistic","realiste","réaliste","photoreal"])}
    def mat(self,color):
        m={"roughness":0.55,"metallic":0.05,"emissive":[0,0,0],"emissive_strength":1.0,"alpha":1.0,"clearcoat":0.0,"clearcoat_roughness":0.25,"ior":1.5,"sheen":0.0}
        if self.style["neon"]: m.update(roughness=.25,emissive=[c*.75 for c in color],emissive_strength=2.4,clearcoat=.6)
        if self.style["gold"] or self.style["metal"]: m.update(roughness=.24,metallic=.92,clearcoat=.35)
        if self.style["glass"]: m.update(roughness=.06,metallic=.05,alpha=.5,clearcoat=1.0,ior=1.52)
        if self.style["wood"]: m.update(roughness=.88,metallic=0,sheen=.25)
        return m
    def add(self,group,name,kind,pos,scale,color,rot=(0,0,0),params=None):
        self.objects.append({"name":name,"group":group,"kind":kind,"position":[round(float(x),4) for x in pos],
          "rotation_deg":[float(x) for x in rot],"scale":[round(float(x),4) for x in scale],
          "color":[float(c) for c in color],"material":self.mat(color),"params":params or {}})
    def build(self,entity,base,color):
        x,y,z=base; g=entity; c=color
        dark=tuple(v*.45 for v in c); light=tuple(min(1,v+.25) for v in c)
        white=COLORS["white"]; black=COLORS["black"]; brown=COLORS["brown"]; green=COLORS["green"]; gray=COLORS["gray"]
        if entity=="robot":
            self.add(g,"legs","box",(x-.28,y+.45,z),(.38,.9,.45),dark); self.add(g,"legs","box",(x+.28,y+.45,z),(.38,.9,.45),dark)
            self.add(g,"body","box",(x,y+1.45,z),(1.25,1.15,.75),c); self.add(g,"chest light","sphere",(x,y+1.55,z+.42),(.22,.22,.1),COLORS["cyan"])
            self.add(g,"arm","capsule",(x-.85,y+1.45,z),(.24,.85,.24),dark,(0,0,18)); self.add(g,"arm","capsule",(x+.85,y+1.45,z),(.24,.85,.24),dark,(0,0,-18))
            self.add(g,"head","box",(x,y+2.45,z),(.95,.75,.8),light)
            self.add(g,"eye","sphere",(x-.22,y+2.52,z+.42),(.11,.11,.06),COLORS["cyan"]); self.add(g,"eye","sphere",(x+.22,y+2.52,z+.42),(.11,.11,.06),COLORS["cyan"])
            self.add(g,"antenna","cylinder",(x,y+3.05,z),(.035,.45,.035),gray); self.add(g,"antenna ball","sphere",(x,y+3.32,z),(.13,.13,.13),COLORS["red"])
        elif entity in ("house","castle"):
            castle=entity=="castle"; w=2.6 if castle else 2.2
            self.add(g,"walls","box",(x,y+.85,z),(w,1.7,1.9),c if castle else COLORS["cream"])
            self.add(g,"roof","pyramid",(x,y+2.25,z),(w+.45,1.15,2.3),dark if castle else COLORS["red"],(0,45,0))
            self.add(g,"door","box",(x,y+.55,z+.98),(.55,1.1,.08),brown)
            for dx in (-.7,.7): self.add(g,"window","box",(x+dx,y+1.15,z+.98),(.42,.42,.07),COLORS["cyan"])
            if castle:
                for dx in (-1.35,1.35):
                    self.add(g,"tower","cylinder",(x+dx,y+1.25,z),(.48,2.5,.48),light)
                    self.add(g,"tower roof","cone",(x+dx,y+3.0,z),(.62,1.0,.62),COLORS["purple"])
        elif entity=="tree":
            self.add(g,"trunk","cylinder",(x,y+.75,z),(.22,1.5,.22),brown)
            for i,(yy,r) in enumerate([(1.65,1.05),(2.35,.82),(3.0,.58)]): self.add(g,"foliage","cone",(x,y+yy,z),(r,1.35,r),c if i==1 else green)
        elif entity=="car":
            self.add(g,"body","box",(x,y+.55,z),(2.7,.65,1.25),c); self.add(g,"cabin","box",(x-.1,y+1.05,z),(1.35,.65,1.1),dark)
            self.add(g,"windshield","box",(x+.58,y+1.05,z),(.08,.5,.95),COLORS["cyan"])
            for dx in (-.9,.9):
                for dz in (-.68,.68): self.add(g,"wheel","cylinder",(x+dx,y+.32,z+dz),(.34,.18,.34),black,(90,0,0))
            for dz in (-.4,.4): self.add(g,"headlight","sphere",(x+1.38,y+.62,z+dz),(.11,.11,.08),COLORS["yellow"])
        elif entity=="rocket":
            self.add(g,"body","capsule",(x,y+1.7,z),(.62,1.75,.62),white); self.add(g,"nose","cone",(x,y+3.25,z),(.58,.9,.58),c)
            self.add(g,"window","torus",(x,y+2.15,z+.58),(.28,.28,.28),COLORS["cyan"],params={"tube":.18})
            for a in (0,120,240):
                dx,dz=math.sin(math.radians(a))*.68,math.cos(math.radians(a))*.68
                self.add(g,"fin","box",(x+dx,y+.55,z+dz),(.12,1.0,.55),c,(0,a,12))
            self.add(g,"flame","cone",(x,y-.05,z),(.42,1.0,.42),COLORS["orange"],(180,0,0))
        elif entity=="chair":
            self.add(g,"seat","box",(x,y+.72,z),(1.05,.16,1.0),c); self.add(g,"back","box",(x,y+1.35,z-.46),(1.05,1.25,.14),dark)
            for dx in (-.43,.43):
                for dz in (-.4,.4): self.add(g,"leg","cylinder",(x+dx,y+.35,z+dz),(.06,.7,.06),brown)
        elif entity=="table":
            self.add(g,"top","box",(x,y+1.0,z),(2.2,.16,1.25),c)
            for dx in (-.95,.95):
                for dz in (-.48,.48): self.add(g,"leg","box",(x+dx,y+.48,z+dz),(.13,.95,.13),dark)
        elif entity=="lamp":
            self.add(g,"base","cylinder",(x,y+.08,z),(.42,.16,.42),dark); self.add(g,"stem","cylinder",(x,y+.85,z),(.06,1.55,.06),gray)
            self.add(g,"shade","cone",(x,y+1.95,z),(.72,.85,.72),c); self.add(g,"bulb","sphere",(x,y+1.68,z),(.24,.24,.24),COLORS["yellow"])
        elif entity=="snowman":
            self.add(g,"body","sphere",(x,y+.62,z),(.72,.62,.72),white); self.add(g,"body","sphere",(x,y+1.55,z),(.5,.48,.5),white); self.add(g,"head","sphere",(x,y+2.28,z),(.36,.36,.36),white)
            self.add(g,"nose","cone",(x,y+2.28,z+.48),(.1,.55,.1),COLORS["orange"],(90,0,0))
            self.add(g,"hat","cylinder",(x,y+2.72,z),(.34,.42,.34),black); self.add(g,"scarf","torus",(x,y+1.98,z),(.34,.34,.34),c,(90,0,0),{"tube":.22})
        elif entity in ("dog","cat"):
            self.add(g,"body","capsule",(x,y+.72,z),(.48,.95,.42),c,(0,0,90)); self.add(g,"head","sphere",(x+.82,y+1.05,z),(.42,.4,.4),light)
            for dz in (-.22,.22):
                self.add(g,"ear","cone",(x+.68,y+1.48,z+dz),(.16,.42,.16),dark)
                self.add(g,"eye","sphere",(x+1.18,y+1.12,z+dz*.55),(.055,.055,.04),black)
            for dx in (-.48,.48):
                for dz in (-.25,.25): self.add(g,"leg","capsule",(x+dx,y+.3,z+dz),(.13,.38,.13),dark)
            self.add(g,"tail","capsule",(x-.82,y+1.0,z),(.1,.55,.1),dark,(0,0,-55))
            if entity=="dog": self.add(g,"snout","box",(x+1.18,y+.92,z),(.34,.24,.3),light)
        elif entity=="bridge":
            self.add(g,"deck","box",(x,y+1.0,z),(4.2,.28,1.25),c)
            for dx in (-1.8,1.8): self.add(g,"pillar","box",(x+dx,y+.45,z),(.45,.95,1.0),gray)
            for dz in (-.58,.58):
                self.add(g,"rail","box",(x,y+1.55,z+dz),(4.2,.1,.08),dark)
                for dx in (-1.8,-.9,0,.9,1.8): self.add(g,"post","cylinder",(x+dx,y+1.3,z+dz),(.045,.55,.045),dark)
            self.add(g,"arch","torus",(x,y+.55,z),(.95,.95,.95),light,(0,0,0),{"tube":.13})
        elif entity=="boat":
            self.add(g,"hull","box",(x,y+.45,z),(2.8,.65,1.05),c); self.add(g,"bow","pyramid",(x+1.65,y+.45,z),(.75,.65,1.0),dark,(0,0,-90))
            self.add(g,"mast","cylinder",(x,y+1.55,z),(.055,2.2,.055),brown)
            self.add(g,"sail","pyramid",(x+.42,y+1.65,z),(.85,1.65,.08),white,(0,0,-8))
        elif entity=="plane":
            self.add(g,"fuselage","capsule",(x,y+1.0,z),(.42,1.65,.42),white,(0,0,90)); self.add(g,"nose","cone",(x+1.85,y+1.0,z),(.38,.75,.38),c,(0,0,-90))
            self.add(g,"wing","box",(x,y+1.05,z),(1.0,.1,3.2),c); self.add(g,"tail wing","box",(x-1.55,y+1.25,z),(.55,.09,1.35),dark)
            self.add(g,"tail fin","box",(x-1.55,y+1.55,z),(.55,.75,.09),c)
        elif entity=="person":
            self.add(g,"legs","capsule",(x-.24,y+.55,z),(.19,.65,.19),dark); self.add(g,"legs","capsule",(x+.24,y+.55,z),(.19,.65,.19),dark)
            self.add(g,"torso","capsule",(x,y+1.55,z),(.48,.75,.34),c); self.add(g,"head","sphere",(x,y+2.55,z),(.38,.42,.38),COLORS["beige"])
            self.add(g,"hair","sphere",(x,y+2.78,z-.04),(.4,.25,.4),brown)
            self.add(g,"arm","capsule",(x-.68,y+1.6,z),(.15,.65,.15),c,(0,0,22)); self.add(g,"arm","capsule",(x+.68,y+1.6,z),(.15,.65,.15),c,(0,0,-22))
            if any(w in self.text for w in ["knight","chevalier","warrior","guerrier","sword","epee"]):
                self.add(g,"sword blade","box",(x+1.05,y+1.25,z),(.08,1.25,.03),gray,(0,0,-35))
                self.add(g,"shield","cylinder",(x-.82,y+1.45,z+.2),(.48,.08,.58),COLORS["gold"],(90,0,0))
        elif entity=="dragon":
            self.add(g,"body","capsule",(x,y+1.0,z),(.62,1.25,.55),c,(0,0,90)); self.add(g,"neck","capsule",(x+1.15,y+1.55,z),(.32,.75,.32),light,(0,0,-35))
            self.add(g,"head","box",(x+1.72,y+2.05,z),(.82,.48,.55),c); self.add(g,"snout","box",(x+2.18,y+1.92,z),(.48,.3,.42),dark)
            for dz in (-.2,.2): self.add(g,"horn","cone",(x+1.45,y+2.48,z+dz),(.12,.55,.12),COLORS["cream"],(0,0,-25))
            for dz in (-.75,.75): self.add(g,"wing","pyramid",(x-.25,y+2.0,z+dz),(1.35,1.5,.1),COLORS["purple"],(18 if dz>0 else -18,0,28))
            for dx in (-.65,.65):
                for dz in (-.35,.35): self.add(g,"leg","capsule",(x+dx,y+.38,z+dz),(.18,.45,.18),dark)
            self.add(g,"tail","cone",(x-1.65,y+.85,z),(.34,1.7,.34),dark,(0,0,100))
            self.add(g,"fire","cone",(x+2.75,y+1.9,z),(.28,.9,.28),COLORS["orange"],(0,0,-90))
        elif entity=="tower":
            self.add(g,"building","box",(x,y+1.9,z),(1.45,3.8,1.45),c)
            for yy in (.7,1.45,2.2,2.95):
                for dx in (-.38,.38): self.add(g,"window","box",(x+dx,y+yy,z+.74),(.34,.42,.05),COLORS["cyan"])
            self.add(g,"roof","box",(x,y+3.9,z),(1.65,.18,1.65),dark); self.add(g,"antenna","cylinder",(x,y+4.45,z),(.035,1.0,.035),gray)
        elif entity=="mountain":
            self.add(g,"mountain","cone",(x,y+1.5,z),(1.65,3.0,1.65),gray); self.add(g,"snow cap","cone",(x,y+2.65,z),(.58,1.05,.58),white)
            self.add(g,"side peak","cone",(x+1.25,y+1.0,z+.25),(1.0,2.0,1.0),dark)
        elif entity=="flower":
            self.add(g,"stem","cylinder",(x,y+.75,z),(.055,1.5,.055),green); self.add(g,"leaf","sphere",(x+.28,y+.72,z),(.34,.09,.16),green,(0,0,-25))
            self.add(g,"center","sphere",(x,y+1.65,z+.08),(.24,.24,.16),COLORS["yellow"])
            for i in range(8):
                a=2*math.pi*i/8; self.add(g,"petal","sphere",(x+math.cos(a)*.45,y+1.65+math.sin(a)*.45,z),(.27,.17,.09),c,(0,0,math.degrees(a)))
        elif entity=="mushroom":
            self.add(g,"stem","cylinder",(x,y+.65,z),(.34,1.3,.34),COLORS["cream"]); self.add(g,"cap","sphere",(x,y+1.38,z),(.95,.52,.95),c)
            for dx,dz in [(-.42,.2),(.1,.48),(.48,-.18)]: self.add(g,"spot","sphere",(x+dx,y+1.72,z+dz),(.14,.06,.14),white)
        elif entity=="sword":
            self.add(g,"blade","box",(x,y+1.65,z),(.18,2.5,.045),gray); self.add(g,"tip","pyramid",(x,y+3.12,z),(.2,.5,.06),light)
            self.add(g,"guard","box",(x,y+.38,z),(.95,.14,.16),COLORS["gold"]); self.add(g,"grip","cylinder",(x,y+.02,z),(.09,.62,.09),brown); self.add(g,"pommel","sphere",(x,y-.38,z),(.16,.16,.16),c)
        elif entity=="crown":
            self.add(g,"band","cylinder",(x,y+.42,z),(.85,.55,.85),COLORS["gold"])
            for i in range(8):
                a=2*math.pi*i/8; self.add(g,"point","cone",(x+math.cos(a)*.72,y+1.05,z+math.sin(a)*.72),(.18,.75,.18),COLORS["gold"])
            self.add(g,"gem","sphere",(x,y+.45,z+.86),(.18,.22,.09),c)
        elif entity=="heart":
            self.add(g,"heart lobe","sphere",(x-.38,y+1.65,z),(.48,.48,.34),c); self.add(g,"heart lobe","sphere",(x+.38,y+1.65,z),(.48,.48,.34),c)
            self.add(g,"heart point","cone",(x,y+.82,z),(.78,1.55,.36),c,(180,0,0))
        elif entity=="planet":
            self.add(g,"planet","sphere",(x,y+1.55,z),(1.05,1.05,1.05),c)
            self.add(g,"ring","torus",(x,y+1.55,z),(1.55,1.55,1.55),COLORS["gold"],(72,0,-18),{"tube":.1})
            self.add(g,"moon","sphere",(x+1.75,y+2.45,z-.4),(.28,.28,.28),gray)
        elif entity=="island":
            self.add(g,"island","cylinder",(x,y+.35,z),(2.2,.7,1.65),COLORS["beige"]); self.add(g,"grass","cylinder",(x,y+.74,z),(1.95,.12,1.42),green)
            self.build("tree",(x-.75,y+.78,z),green); self.build("house",(x+.75,y+.78,z),c)
        elif entity=="lighthouse":
            for i in range(4): self.add(g,"stripe","cylinder",(x,y+.55+i*1.05,z),(.62-i*.07,1.05,.62-i*.07),c if i%2==0 else white)
            self.add(g,"lamp room","cylinder",(x,y+4.65,z),(.42,.62,.42),COLORS["yellow"]); self.add(g,"roof","cone",(x,y+5.35,z),(.58,.8,.58),dark)
            self.add(g,"beam","cone",(x+1.7,y+4.65,z),(.5,3.0,.5),COLORS["yellow"],(0,0,-90))
        elif entity=="windmill":
            self.add(g,"tower","cylinder",(x,y+1.5,z),(.75,3.0,.75),COLORS["cream"]); self.add(g,"roof","cone",(x,y+3.45,z),(.95,1.0,.95),c)
            for a in (0,90,180,270):
                dx,dy=math.cos(math.radians(a))*1.05,math.sin(math.radians(a))*1.05
                self.add(g,"blade","box",(x+dx,y+3.1+dy,z+.85),(.28,1.9,.06),white,(0,0,a+90))
            self.add(g,"hub","sphere",(x,y+3.1,z+.9),(.2,.2,.2),dark)
        elif entity=="ferris":
            self.add(g,"wheel","torus",(x,y+2.6,z),(2.0,2.0,2.0),c,params={"tube":.07})
            for i in range(8):
                a=2*math.pi*i/8; self.add(g,"cabin","box",(x+math.cos(a)*2.0,y+2.6+math.sin(a)*2.0,z),(.42,.5,.42),palette_cabin(i) if False else [COLORS["red"],COLORS["blue"],COLORS["yellow"],COLORS["purple"]][i%4])
                self.add(g,"spoke","cylinder",(x+math.cos(a)*1.0,y+2.6+math.sin(a)*1.0,z),(.035,2.0,.035),gray,(0,0,math.degrees(a)-90))
            for dx in (-1.1,1.1): self.add(g,"leg","cylinder",(x+dx/2,y+1.25,z),(.09,2.9,.09),dark,(0,0,24 if dx<0 else -24))
        elif entity=="balloon":
            self.add(g,"envelope","sphere",(x,y+3.2,z),(1.25,1.45,1.25),c)
            for a in range(0,360,60):
                self.add(g,"stripe","torus",(x,y+3.2,z),(1.26,1.46,1.26),white,(0,a,0),{"tube":.045})
            self.add(g,"basket","box",(x,y+1.05,z),(.75,.65,.75),brown)
            for dx in (-.32,.32):
                for dz in (-.32,.32): self.add(g,"rope","cylinder",(x+dx,y+1.75,z+dz),(.025,.85,.025),dark)
        elif entity=="train":
            self.add(g,"locomotive","box",(x,y+.85,z),(2.6,1.1,1.15),c); self.add(g,"cab","box",(x-.85,y+1.75,z),(.95,1.15,1.1),dark)
            self.add(g,"chimney","cylinder",(x+.95,y+1.75,z),(.18,.8,.18),black); self.add(g,"boiler","cylinder",(x+.45,y+1.25,z),(.48,1.7,.48),light,(0,0,90))
            for dx in (-1.0,-.25,.65,1.15):
                for dz in (-.62,.62): self.add(g,"wheel","cylinder",(x+dx,y+.34,z+dz),(.34,.14,.34),black,(90,0,0))
            self.add(g,"track","box",(x,y+.05,z),(4.4,.1,.18),gray)
        elif entity=="helicopter":
            self.add(g,"body","capsule",(x,y+1.35,z),(.62,1.25,.55),c,(0,0,90)); self.add(g,"cockpit","sphere",(x+.85,y+1.45,z),(.48,.45,.48),COLORS["cyan"])
            self.add(g,"tail","cylinder",(x-1.55,y+1.55,z),(.13,1.7,.13),dark,(0,0,90)); self.add(g,"tail fin","box",(x-2.35,y+1.8,z),(.08,.75,.4),c)
            self.add(g,"rotor","box",(x,y+2.25,z),(3.6,.06,.28),gray); self.add(g,"rotor","box",(x,y+2.25,z),(.28,.06,3.6),gray)
            for dz in (-.45,.45): self.add(g,"skid","cylinder",(x,y+.35,z+dz),(.05,2.0,.05),dark,(0,0,90))
        elif entity=="bicycle":
            for dx in (-.95,.95): self.add(g,"wheel","torus",(x+dx,y+.62,z),(.58,.58,.58),black,params={"tube":.07})
            self.add(g,"frame","cylinder",(x,y+1.0,z),(.05,1.75,.05),c,(0,0,72)); self.add(g,"frame","cylinder",(x-.35,y+.95,z),(.05,1.25,.05),c,(0,0,-38))
            self.add(g,"seat","box",(x-.55,y+1.48,z),(.5,.1,.28),brown); self.add(g,"handlebar","cylinder",(x+.82,y+1.55,z),(.04,.75,.04),gray,(90,0,0))
        elif entity=="tent":
            self.add(g,"tent","prism",(x,y+.85,z),(2.2,1.7,2.4),c); self.add(g,"door","prism",(x,y+.62,z+1.22),(.85,1.25,.06),dark)
            self.add(g,"flag pole","cylinder",(x,y+2.05,z),(.03,.8,.03),gray); self.add(g,"flag","box",(x+.28,y+2.32,z),(.55,.32,.03),COLORS["red"])
        elif entity=="igloo":
            self.add(g,"dome","sphere",(x,y+.55,z),(1.45,1.05,1.45),white); self.add(g,"entrance","capsule",(x,y+.45,z+1.35),(.42,.75,.42),COLORS["cream"],(90,0,0))
            for i in range(3): self.add(g,"ice ring","torus",(x,y+.35+i*.42,z),(1.42-i*.28,1.42-i*.28,1.42-i*.28),COLORS["cyan"],(90,0,0),{"tube":.035})
        elif entity=="cactus":
            self.add(g,"trunk","capsule",(x,y+1.25,z),(.42,1.35,.42),COLORS["green"])
            for sgn in (-1,1):
                self.add(g,"arm","capsule",(x+sgn*.72,y+1.55,z),(.22,.65,.22),green); self.add(g,"arm bend","capsule",(x+sgn*.48,y+1.18,z),(.2,.45,.2),green,(0,0,90))
            self.add(g,"flower","sphere",(x,y+2.72,z),(.2,.14,.2),COLORS["pink"])
        elif entity=="palm":
            for i in range(4): self.add(g,"trunk","cylinder",(x+i*.16,y+.55+i*.95,z),(.17,1.05,.17),brown,(0,0,-9))
            for a in range(0,360,45):
                dx,dz=math.cos(math.radians(a))*1.05,math.sin(math.radians(a))*1.05
                self.add(g,"frond","capsule",(x+.62+dx,y+4.15,z+dz),(.13,1.15,.2),green,(math.degrees(math.sin(math.radians(a)))*.0,a,68))
            for dx in (-.22,.22): self.add(g,"coconut","sphere",(x+.62+dx,y+3.82,z),(.18,.18,.18),brown)
        elif entity=="fountain":
            self.add(g,"basin","cylinder",(x,y+.35,z),(1.65,.7,1.65),gray); self.add(g,"water","disc",(x,y+.72,z),(1.45,1,1.45),COLORS["cyan"])
            self.add(g,"column","cylinder",(x,y+1.25,z),(.2,1.3,.2),light); self.add(g,"upper basin","cylinder",(x,y+1.95,z),(.8,.22,.8),gray)
            self.add(g,"jet","cone",(x,y+2.65,z),(.3,1.1,.3),COLORS["cyan"])
            for a in range(0,360,60): self.add(g,"drop","sphere",(x+math.cos(math.radians(a))*.85,y+1.55,z+math.sin(math.radians(a))*.85),(.09,.14,.09),COLORS["cyan"])
        elif entity=="sofa":
            self.add(g,"seat","rounded_box",(x,y+.62,z),(2.5,.55,1.05),c); self.add(g,"back","rounded_box",(x,y+1.25,z-.42),(2.5,1.05,.32),dark)
            for dx in (-1.18,1.18): self.add(g,"armrest","rounded_box",(x+dx,y+.95,z),(.38,.95,1.05),c)
            for dx in (-.6,.6): self.add(g,"cushion","rounded_box",(x+dx,y+.98,z+.08),(.95,.28,.78),light)
        elif entity=="bed":
            self.add(g,"frame","box",(x,y+.42,z),(2.7,.5,1.7),brown); self.add(g,"mattress","rounded_box",(x,y+.82,z),(2.6,.35,1.6),white)
            self.add(g,"blanket","rounded_box",(x+.35,y+1.0,z),(1.75,.22,1.62),c); self.add(g,"pillow","rounded_box",(x-1.0,y+1.05,z),(.62,.24,1.05),COLORS["cream"])
            self.add(g,"headboard","box",(x-1.42,y+1.15,z),(.16,1.7,1.7),dark)
        elif entity=="bookshelf":
            self.add(g,"frame","box",(x,y+1.55,z),(2.0,3.1,.42),brown)
            cols=[COLORS["red"],COLORS["blue"],COLORS["green"],COLORS["yellow"],COLORS["purple"],COLORS["orange"]]
            for shelf in range(4):
                self.add(g,"shelf","box",(x,y+.35+shelf*.75,z+.24),(1.85,.08,.34),dark)
                for i in range(6): self.add(g,"book","box",(x-.78+i*.3,y+.68+shelf*.75,z+.26),(.2,.58,.26),cols[(i+shelf)%6],(0,0,4 if i==5 else 0))
        elif entity=="guitar":
            self.add(g,"body","sphere",(x,y+.95,z),(.78,.95,.24),c); self.add(g,"body upper","sphere",(x,y+1.65,z),(.58,.62,.24),light)
            self.add(g,"sound hole","disc",(x,y+1.35,z+.25),(.28,1,.28),black,(90,0,0))
            self.add(g,"neck","box",(x,y+2.75,z),(.24,1.65,.1),brown); self.add(g,"head","box",(x,y+3.72,z),(.34,.45,.1),dark)
            for dx in (-.07,0,.07): self.add(g,"string","cylinder",(x+dx,y+2.35,z+.16),(.012,2.5,.012),gray)
        elif entity=="spaceship":
            self.add(g,"saucer","disc",(x,y+1.25,z),(1.85,2.2,1.85),gray); self.add(g,"dome","sphere",(x,y+1.72,z),(.78,.55,.78),COLORS["cyan"])
            for a in range(0,360,45): self.add(g,"light","sphere",(x+math.cos(math.radians(a))*1.55,y+1.12,z+math.sin(math.radians(a))*1.55),(.13,.13,.13),COLORS["yellow"])
            self.add(g,"beam","cone",(x,y+.45,z),(.85,1.5,.85),COLORS["cyan"],(180,0,0))
        elif entity=="submarine":
            self.add(g,"hull","capsule",(x,y+1.0,z),(.62,1.75,.62),c,(0,0,90)); self.add(g,"tower","box",(x-.25,y+1.85,z),(.75,.75,.62),dark)
            self.add(g,"periscope","cylinder",(x-.25,y+2.55,z),(.06,.75,.06),gray)
            for dx in (-.8,0,.8): self.add(g,"porthole","disc",(x+dx,y+1.05,z+.62),(.2,1,.2),COLORS["cyan"],(90,0,0))
            self.add(g,"propeller","box",(x-2.05,y+1.0,z),(.08,1.15,.18),gray)
        elif entity=="gear":
            self.add(g,"gear","gear",(x,y+1.35,z),(1.25,1.25,1.25),c); self.add(g,"hub","cylinder",(x,y+1.35,z),(.34,.55,.34),dark,(90,0,0))
            self.add(g,"small gear","gear",(x+1.85,y+.82,z),(0.72,0.72,0.72),COLORS["orange"],(0,0,15))
        elif entity=="terrain":
            self.add(g,"terrain","terrain",(x,y+.15,z),(7,1.6,5),c,params={"seed":7,"amp":.32})
            for dx,dz in [(-2.2,-1.1),(1.8,.9),(2.6,-1.3)]: self.build("tree",(x+dx,y+.55,z+dz),green)
        elif entity=="arch":
            self.add(g,"arch","arch",(x,y+.15,z),(1.65,2.2,1.65),c)
            for dx in (-1.65,1.65): self.add(g,"pillar","box",(x+dx,y+.65,z),(.42,1.3,.5),dark)
        elif entity=="helix":
            self.add(g,"helix","helix",(x,y+1.65,z),(1.15,3.1,1.15),c)
            self.add(g,"helix twin","helix",(x,y+1.65,z),(1.15,3.1,1.15),COLORS["cyan"],(0,180,0))
            for i in range(7): self.add(g,"rung","cylinder",(x,y+.45+i*.42,z),(.035,.95,.035),white,(0,i*51,90))
        elif entity=="crystal":
            for i,(dx,h,tilt) in enumerate([(-.65,1.7,-14),(0,2.6,0),(.65,1.9,14),(.3,1.25,7)]):
                self.add(g,"crystal","cone",(x+dx,y+h/2,z),(0.42,h,0.42),[c,COLORS["purple"],COLORS["cyan"],COLORS["pink"]][i],(0,0,tilt))
            self.add(g,"rock base","icosphere",(x,y+.22,z),(1.15,.42,.85),gray)
        elif entity=="volcano":
            self.add(g,"volcano","cone",(x,y+1.45,z),(1.9,2.9,1.9),COLORS["brown"]); self.add(g,"lava","disc",(x,y+2.92,z),(.55,1,.55),COLORS["orange"])
            self.add(g,"lava flow","tube",(x+.75,y+1.75,z+.75),(.55,1.7,.55),COLORS["red"],(0,0,55))
            for dx,dy in [(-.3,3.55),(.15,3.9),(.5,4.25)]: self.add(g,"smoke","sphere",(x+dx,y+dy,z),(.34,.3,.34),gray)
        elif entity in ("city","forest","park"):
            if entity=="city":
                for i,dx in enumerate([-2.2,-.75,.75,2.2]): self.build("tower",(x+dx,y,z+(i%2)*.7-.35),[c,COLORS["blue"],COLORS["purple"],COLORS["orange"]][i])
            else:
                for dx,dz in [(-2,-.6),(-.7,.5),(.7,-.5),(2,.55),(0,-1.2)]: self.build("tree",(x+dx,y,z+dz),green)
                if entity=="park": self.build("lamp",(x,y,z+1.1),COLORS["yellow"]); self.build("chair",(x+1.2,y,z+1.0),brown)
        else:
            scale={"box":(1.4,1.4,1.4),"sphere":(.85,.85,.85),"cylinder":(.65,1.7,.65),"cone":(.85,1.8,.85),
                   "torus":(.9,.9,.9),"gear":(1.1,1.1,1.1),"terrain":(6,1.4,4.5),"arch":(1.5,2,1.5),"helix":(1,2.8,1),"icosphere":(.9,.9,.9),"rounded_box":(1.3,1.3,1.3),"disc":(1,1,1),"prism":(1.6,1.4,1.6),"tube":(1.4,1.4,1.4),"pyramid":(1.5,1.8,1.5),"capsule":(.55,1.5,.55),"star":(1.0,1.0,1.0),"vase":(.85,1.8,.85)}.get(entity,(1,1,1))
            yy=scale[1]/2 if entity!="torus" else .95
            self.add(g,entity,entity,(x,y+yy,z),scale,c,(0,0,0),{"tube":.3} if entity=="torus" else None)

def _find_entities(text):
    found=[]
    for entity,aliases in ALIASES.items():
        for alias in aliases:
            for m in re.finditer(r"\b"+re.escape(alias)+r"(?:s|es|x)?\b",text):
                found.append((m.start(),m.end(),entity,alias))
    found.sort()
    # remove overlaps, prefer longest alias at same start
    out=[]
    for item in sorted(found,key=lambda v:(v[0],-(v[1]-v[0]))):
        if any(item[0]<o[1] and item[1]>o[0] for o in out): continue
        out.append(item)
    return sorted(out)

def _color_near(text,start,end,fallback):
    window=text[max(0,start-32):min(len(text),end+32)]
    hits=[]
    for name,color in COLORS.items():
        for m in re.finditer(r"\b"+name+r"\b",window): hits.append((abs((max(0,start-32)+m.start())-start),color))
    return min(hits)[1] if hits else fallback

def _count_near(text,start):
    before=text[max(0,start-40):start].strip()
    m=re.search(r"(\d+)(?:\s+\w+){0,3}\s*$",before)
    if m: return max(1,min(12,int(m.group(1))))
    for word,n in NUMBERS.items():
        if re.search(r"\b"+word+r"\b(?:\s+\w+){0,3}\s*$",before): return n
    return 1

def plan_scene(prompt:str, detail:int=2)->dict[str,Any]:
    prompt=(prompt or "").strip()[:600] or "a blue robot next to a red house and three green trees"
    b=Builder(prompt); text=b.text
    entities=_find_entities(text)
    palette=[COLORS["blue"],COLORS["red"],COLORS["purple"],COLORS["orange"],COLORS["green"],COLORS["pink"]]
    scale=1.0
    if any(w in text for w in ["giant","huge","enorme","geant","immense"]): scale=1.55
    if any(w in text for w in ["tiny","small","petit","mini"]): scale=.62
    if any(w in text for w in ["tall","grand","haute","haut"]): scale=max(scale,1.25)
    if not entities:
        # Original abstract sculpture: any words become a deterministic composition.
        seed=int(hashlib.sha256(text.encode()).hexdigest()[:8],16)
        color=_color_near(text,0,len(text),palette[seed%len(palette)])
        b.add("sculpture","pedestal","cylinder",(0,.25,0),(1.25,.5,1.25),COLORS["gray"])
        kinds=["torus","sphere","cone","star","capsule","vase"]
        for i in range(5):
            kind=kinds[(seed>>i*3)%len(kinds)]; a=i*2*math.pi/5
            b.add("sculpture",kind,kind,(math.cos(a)*.75,1.15+i*.38,math.sin(a)*.75),(.55,.75,.55),palette[(seed+i)%len(palette)],(i*13,i*29,i*7),{"tube":.28})
        b.add("sculpture","core","sphere",(0,2.15,0),(.62,.62,.62),color)
        entities=[(0,len(text),"abstract sculpture","")]
    else:
        # Expand counts, then lay groups left-to-right; "on/sur" stacks later group.
        jobs=[]
        for idx,(start,end,entity,alias) in enumerate(entities):
            if re.search(r"\b(no|not|without|sans|pas de|aucun|aucune)\b[^,;]{0,24}$",text[max(0,start-32):start]):
                continue
            count=_count_near(text,start); color=_color_near(text,start,end,palette[idx%len(palette)])
            if b.style["gold"] and entity in ("crown","sword","robot","car"): color=COLORS["gold"]
            for k in range(count): jobs.append((entity,color,start,end))
        total=len(jobs); spacing=3.4 if total<=4 else 2.7
        # "A on/sur B": B is the base at centre, A sits on top of it.
        on_pair=None
        if len(entities)>=2:
            between=text[entities[0][1]:entities[1][0]]
            if re.search(r"\b(on|sur|atop)\b",between) and total>=2:
                on_pair=(0,1)
        heights={"planet":2.6,"island":.8,"house":3.4,"castle":3.6,"table":1.1,"mountain":3.0,"tower":4.0,"tree":3.4}
        for i,(entity,color,start,end) in enumerate(jobs):
            x=(i-(total-1)/2)*spacing; y=0; z=0
            if on_pair and i==on_pair[1]: x=0
            if on_pair and i==on_pair[0]:
                x=0; y=heights.get(jobs[on_pair[1]][0],1.7)
            if total>6: x=(i%4-1.5)*3.0; z=(i//4)*3.0-1.5
            # Style is local to the words around this entity, not the whole sentence.
            window=text[max(0,start-16):min(len(text),end+16)]
            saved_style=b.style
            b.style={"neon":any(w in window for w in ["neon","glow","lumineux","brillant"]),
                     "gold":any(w in window for w in ["gold","dore","golden"]),
                     "glass":any(w in window for w in ["glass","verre","transparent","crystal","cristal"]),
                     "wood":any(w in window for w in ["wood","bois","wooden"]),
                     "metal":any(w in window for w in ["metal","metallic","chrome","acier","steel"]),
                     "pastel":False,"lowpoly":False,"realistic":False}
            before=len(b.objects); b.build(entity,(x,y,z),color); b.style=saved_style
            if scale!=1:
                for o in b.objects[before:]:
                    o["position"]=[round(x+(o["position"][0]-x)*scale,4),
                                   round(y+(o["position"][1]-y)*scale,4),
                                   round(z+(o["position"][2]-z)*scale,4)]
                    o["scale"]=[round(v*scale,4) for v in o["scale"]]
    if len(entities)>1 or any(w in text for w in ["scene","park","parc","city","ville","forest","foret","garden","jardin","island","ile"]):
        b.objects.insert(0,{"name":"ground","group":"environment","kind":"plane","position":[0,-0.02,0],"rotation_deg":[0,0,0],
          "scale":[16,1,12],"color":list(COLORS["green"] if any(w in text for w in ["park","parc","forest","foret","garden","jardin"]) else COLORS["gray"]),
          "material":b.mat(COLORS["gray"]),"params":{}})
    # --- environment / lighting preset (three-point rig) ---
    presets={
      "studio":("#dbeafe","#f8fafc",(1,1,1),3.0,(.75,.85,1),1.1,(1,.85,.7),1.6),
      "sunset":("#7c2d12","#f59e0b",(1,.62,.32),3.4,(.45,.35,.8),.7,(1,.45,.75),1.8),
      "night":("#020617","#0f172a",(.55,.7,1),1.5,(.3,.4,.9),.8,(.2,.95,1),2.2),
      "forest":("#052e16","#bbf7d0",(.85,1,.8),2.8,(.4,.8,.55),1.0,(1,.95,.65),1.3),
      "neon":("#12002e","#1e1b4b",(.65,.35,1),2.2,(.1,.9,1),1.6,(1,.2,.85),2.4),
      "snow":("#e0f2fe","#ffffff",(.9,.96,1),2.6,(.65,.8,1),1.2,(1,1,1),1.2),
    }
    preset="studio"
    for name,words in [("neon",["neon","cyberpunk","futuriste"]),("sunset",["sunset","coucher de soleil","dusk","crepuscule","crépuscule"]),("night",["night","nuit","midnight","etoile","étoile"]),
                       ("forest",["forest","foret","forêt","jungle"]),("snow",["snow","neige","winter","hiver","igloo"])]:
        if any(w in text for w in words): preset=name; break
    sky_top,sky_bottom,key_c,key_i,fill_c,fill_i,rim_c,rim_i=presets[preset]
    environment={"preset":preset,"sky_top":sky_top,"sky_bottom":sky_bottom,"fog":preset in ("forest","night"),
      "lights":[
        {"name":"Key","type":"directional","color":list(key_c),"intensity":key_i,"position":[6,9,5]},
        {"name":"Fill","type":"directional","color":list(fill_c),"intensity":fill_i,"position":[-7,4,3]},
        {"name":"Rim","type":"point","color":list(rim_c),"intensity":rim_i*14,"position":[0,5,-7],"range":30},
        {"name":"Ambient","type":"ambient","color":[1,1,1],"intensity":.35,"position":[0,10,0]}]}
    # --- animation directives ---
    anim_words=[("spin",["spin","tourne","rotate","rotation","tournant"]),("bounce",["bounce","rebondit","saute","jumping","jump"]),
                ("float",["float","flotte","levite","lévite","hover"]),("wave",["wave","vague","ondule","dance","danse","dansant"]),
                ("pulse",["pulse","pulse","respire","breathing","heartbeat"])]
    animations=[]
    for kind,words in anim_words:
        if any(w in text for w in words):
            animations.append({"name":kind,"type":kind,"duration":4.0,"loop":True,"target":"all"})
    if not animations and any(w in text for w in ["animated","anime","animé","animation","moving","bouge"]):
        animations.append({"name":"gentle float","type":"float","duration":4.0,"loop":True,"target":"all"})
    scene={"schema":"prompt-3d-studio/scene@2","title":prompt[:90],"prompt":prompt,"units":"metres","up_axis":"Y",
           "detail":detail,"objects":b.objects,"environment":environment,"animations":animations,
           "camera":{"position":[7.5,5.2,9.5],"target":[0,1.4,0],"fov_deg":42},
           "notes":["Original procedural geometry generated locally from the sentence.",
           "Edit the JSON, export it, or open the generated Blender script to refine it.",
           "Lighting: three-point rig (key/fill/rim) exported to glTF KHR_lights_punctual and Blender."]}
    scene["bounds"]=bounds(scene); scene["object_count"]=len(b.objects)
    scene["triangle_estimate"]=sum(triangle_count(o,detail) for o in b.objects)
    return scene
