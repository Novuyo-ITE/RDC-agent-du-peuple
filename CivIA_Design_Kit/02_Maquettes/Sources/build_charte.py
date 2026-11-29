from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
import os

W,H=960,540
NAVY='#003B73'; BLUE='#007FFF'; YELLOW='#F7D618'; RED='#CE1021'
INK='#172638'; MUTED='#526983'; BG='#F1F4F8'; WHITE='#FFFFFF'; PALE='#E7F0FA'; DARK='#0B1829'
for n,f in [('N','Regular'),('NB','Bold')]:
    pdfmetrics.registerFont(TTFont(n,f'/usr/share/fonts/truetype/noto/NotoSans-{f}.ttf'))
c=canvas.Canvas('output/pdf/CivIA_Charte_graphique_v1.1.pdf',pagesize=(W,H))
c.setTitle('CivIA — Charte graphique et design system')
def col(v):return HexColor(v)
def rect(x,y,w,h,fill,r=0,stroke=None):
    c.setFillColor(col(fill));c.setStrokeColor(col(stroke or fill))
    if r:c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=int(bool(stroke)))
    else:c.rect(x,H-y-h,w,h,fill=1,stroke=int(bool(stroke)))
def tx(x,y,s,size=12,color=INK,bold=False):
    c.setFillColor(col(color));c.setFont('NB' if bold else 'N',size);c.drawString(x,H-y-size,s)
def para(x,y,w,s,size=12,color=INK,leading=None,bold=False):
    p=Paragraph(s,ParagraphStyle('p',fontName='NB' if bold else 'N',fontSize=size,leading=leading or size*1.42,textColor=col(color),spaceAfter=0))
    _,h=p.wrap(w,1000);p.drawOn(c,x,H-y-h);return h
def line(x1,y1,x2,y2,color=NAVY,w=1):
    c.setStrokeColor(col(color));c.setLineWidth(w);c.line(x1,H-y1,x2,H-y2)
def bullet(x,y,w,title,body):
    rect(x,y+4,5,19,YELLOW,2);tx(x+15,y,title,14,NAVY,True);para(x+15,y+23,w-15,body,12,MUTED)
def bg(n,k,title,sub=None):
    rect(0,0,W,H,BG);rect(0,0,W,6,NAVY);rect(0,6,130,4,YELLOW)
    tx(40,24,k.upper(),10,MUTED,True);tx(40,44,title,29,NAVY,True)
    if sub:para(40,84,875,sub,12,MUTED)
    line(40,510,920,510,'#D7E0EA')
    tx(40,518,'CivIA  /  Charte graphique  •  v1.1  •  19.11.2026',9,MUTED)
    tx(885,518,f'{n:02d} / 09',9,MUTED,True)
def end():c.showPage()
def card(x,y,w,h,title,body,fill=WHITE):
    rect(x,y,w,h,fill,12);tx(x+16,y+14,title,15,NAVY,True);para(x+16,y+40,w-32,body,12,MUTED)
def mark(x,y,s,base=NAVY,trace=YELLOW):
    # construction vectorielle indicative de la bulle validée
    c.saveState();c.translate(x,H-y-s);c.scale(s/100,s/100)
    c.setFillColor(col(base));p=c.beginPath();p.moveTo(30,96);p.lineTo(70,96);p.curveTo(90,96,100,83,100,65);p.lineTo(100,32);p.curveTo(100,14,87,5,70,5);p.lineTo(31,5);p.curveTo(19,5,12,-4,7,-4);p.curveTo(3,-4,8,7,7,13);p.curveTo(2,20,0,27,0,38);p.lineTo(0,65);p.curveTo(0,83,12,96,30,96);p.close();c.drawPath(p,fill=1,stroke=0)
    c.setStrokeColor(col(trace));c.setLineWidth(4);c.setLineJoin(1);c.setLineCap(1)
    for a,b,d,e in [(20,25,39,43),(39,43,77,43),(39,43,39,63),(45,43,79,77)]:c.line(a,b,d,e)
    for a,b in [(20,25),(39,63),(77,43),(79,77)]:
        c.setFillColor(col(base));c.circle(a,b,5.6,fill=1,stroke=1)
    c.restoreState()
def logo(x,y,s,reverse=False,mono=False):
    base=WHITE if reverse else NAVY
    mark(x,y,s,base, NAVY if reverse else (WHITE if mono else YELLOW))
    # custom C shape: compass ring and red needle; native type for remaining characters
    X=x+s*1.12;cy=y+s*.48;r=s*.32
    c.setStrokeColor(col(base));c.setLineWidth(s*.13);c.arc(X,H-(cy+r),X+2*r,H-(cy-r),42,276)
    cx=X+r; c.setFillColor(col(WHITE if mono and reverse else NAVY if mono else RED));p=c.beginPath();p.moveTo(cx+s*.17,H-(cy-s*.16));p.lineTo(cx+s*.035,H-(cy+s*.035));p.lineTo(cx-s*.17,H-(cy+s*.16));p.lineTo(cx-s*.035,H-(cy-s*.035));p.close();c.drawPath(p,stroke=0,fill=1)
    tx(X+s*.70,y+s*.043,'iv',s*.79,base,True)
    ivw=pdfmetrics.stringWidth('iv','NB',s*.79)
    tx(X+s*.70+ivw,y+s*.043,'IA',s*.79,base if mono else YELLOW,True)
def photo_logo(x,y,w,h):
    # image approuvée (recadrage à l'intérieur de la composition PDF)
    c.drawImage('generated_images/exec-db20a945-eb77-4bbe-8c7e-4c660627bd46.png',x,H-y-h,w,h,mask='auto')

# 01 cover
rect(0,0,W,H,NAVY);rect(0,0,13,H,YELLOW)
tx(44,33,'IDENTITÉ DE MARQUE  /  DESIGN SYSTEM',12,'#BFD8F5',True)
rect(44,74,872,227,WHITE,16);photo_logo(158,82,644,215)
tx(44,325,'Charte graphique',40,WHITE,True)
tx(45,384,'Le numérique, dans votre langue.',22,YELLOW,True)
para(45,427,735,'Assistant citoyen numérique • République démocratique du Congo<br/>Référentiel de communication et d’interface pour la conception de l’application.',14,'#E2EBF8')
tx(45,510,'VERSION 1.1  •  19 NOVEMBRE 2026  •  PROJET NON OFFICIEL',10,'#BFD8F5',True)
end()

bg(2,'01 / Plateforme de marque','Une administration plus accessible','CivIA associe la citoyenneté à l’intelligence artificielle pour guider les démarches publiques dans un langage accessible.')
rect(40,125,880,110,NAVY,14);tx(62,141,'Civ  +  IA',28,WHITE,True);tx(63,184,'Citoyenneté + intelligence artificielle',16,YELLOW,True);para(420,151,470,'Un assistant conversationnel, vocal et multilingue qui oriente les citoyens vers les procédures et les sources administratives pertinentes.',15,WHITE)
card(40,252,280,104,'Mission','Faciliter l’accès à l’information administrative et orienter vers les interlocuteurs compétents.')
card(340,252,280,104,'Promesse','Des explications claires, structurées et accessibles dans la langue choisie.')
card(640,252,280,104,'Personnalité','Rassurante, sobre, contemporaine et inclusive.')
bullet(40,382,425,'Signature','Le numérique, dans votre langue.')
bullet(490,382,430,'Cadre institutionnel','Ne pas laisser entendre que CivIA est une plateforme officielle avant validation et habilitation des autorités.')
end()

bg(3,'02 / Logo','Le symbole et son sens','Le logo n° 2 validé constitue la référence visuelle. Il associe trois idées dans une composition claire.')
rect(40,124,880,192,WHITE,14);photo_logo(210,130,540,180)
card(40,333,280,132,'Bulle de dialogue','Le citoyen échange avec un assistant accessible. Son contour arrondi apporte proximité et simplicité.')
card(340,333,280,132,'Circuit connecté','Un point d’entrée et plusieurs branches évoquent les services publics interconnectés et les parcours numériques.')
card(640,333,280,132,'C en boussole','L’aiguille rouge symbolise l’orientation. Le bleu, le jaune et le rouge évoquent la RDC.')
end()

bg(4,'03 / Déclinaisons','Un logo adaptable et cohérent','Utiliser le logo principal par défaut. Les déclinaisons ci-dessous sont des constructions de référence à finaliser en fichiers vectoriels.')
rect(40,126,425,150,WHITE,12);logo(88,158,75);tx(56,252,'Principale / fond clair',11,MUTED,True)
rect(485,126,435,150,NAVY,12);logo(533,158,75,True);tx(501,252,'Inversée / fond institutionnel',11,WHITE,True)
rect(40,294,425,155,WHITE,12);mark(72,322,81);tx(176,325,'Icône mobile',15,NAVY,True);para(176,351,260,'Bulle seule. Conserver des marges et un arrière-plan neutre. Ne pas ajouter le texte dans l’icône.',11,MUTED)
rect(485,294,435,155,WHITE,12);logo(522,322,68,False,True);tx(505,424,'Monochrome / usages contraints',11,MUTED,True)
end()

bg(5,'04 / Règles du logo','Protection et lisibilité','L’identité repose sur des proportions stables et sur la lecture immédiate du nom CivIA.')
rect(40,123,440,254,WHITE,12)
rect(65,150,390,175,BG,7);logo(114,193,66)
line(85,168,435,168,'#9CB2CB');line(85,309,435,309,'#9CB2CB');line(85,168,85,309,'#9CB2CB');line(435,168,435,309,'#9CB2CB')
tx(65,341,'Zone de protection : ≥ ½ hauteur du symbole.',11,MUTED,True)
card(500,123,420,77,'Dimensions minimales','Logo complet : 160 px à l’écran / 40 mm imprimé. Icône : 32 px minimum.')
card(500,211,420,77,'Fonds autorisés','Blanc et fonds clairs unis ; version inversée sur bleu nuit. Toujours privilégier le contraste.')
card(500,299,420,78,'Zone de protection','Conserver un espace libre autour du logo ; aucun texte, image ou bord ne doit l’empiéter.')
rect(40,393,880,90,WHITE,12);tx(56,407,'À proscrire',13,RED,True);para(56,431,842,'Étirer ou incliner le logo • modifier la forme de la bulle ou du circuit • ajouter des graduations au C • modifier les couleurs • utiliser des effets 3D, ombres fortes ou dégradés • placer sur un fond chargé.',12,MUTED)
end()

bg(6,'05 / Couleurs','Une palette institutionnelle','Les couleurs de marque rappellent subtilement la RDC ; les couleurs d’interface sont définies selon leur fonction.')
palette=[(NAVY,'Bleu institutionnel','Marque, titres, navigation'),(BLUE,'Bleu interactif','Liens, sélection, focus'),(YELLOW,'Jaune d’accent','Action vocale, repères'),(RED,'Rouge','Aiguille, alertes')]
for i,(v,n,d) in enumerate(palette):
    x=40+i*225;rect(x,128,205,170,WHITE,12);rect(x+12,140,181,88,v,8);tx(x+13,238,n,13,NAVY,True);tx(x+13,260,v,11,MUTED,True);tx(x+13,278,d,9,MUTED)
for i,(v,n) in enumerate([(WHITE,'Blanc'),(BG,'Fond clair'),(INK,'Texte'),(MUTED,'Texte secondaire'),(DARK,'Fond sombre'),(PALE,'Carte active')]):
    x=40+i*149;rect(x,319,136,77,WHITE,8);rect(x+8,327,42,34,v,5, '#D8E0E9' if v==WHITE else None);tx(x+56,328,n,9,NAVY,True);tx(x+56,345,v,10,MUTED)
para(40,421,880,'<b>Règle d’usage :</b> le bleu institutionnel domine. Le jaune est réservé aux actions clés, avec texte bleu foncé. Le rouge est réservé aux alertes et à l’aiguille. Les textes et les états ne doivent jamais reposer sur la couleur seule.',13,INK)
end()

bg(7,'06 / Typographie & composants','Un langage visuel commun','Typographies cibles : Manrope pour les titres, Inter pour les textes d’interface. Les exemples ci-dessous sont des spécifications.')
rect(40,125,420,351,WHITE,12)
tx(57,141,'HIÉRARCHIE TYPOGRAPHIQUE',10,MUTED,True)
for i,(txt,sz,desc) in enumerate([('Bonjour !',30,'Titre écran • Manrope Bold 28/34'),('Vos démarches',20,'Titre section • Manrope SemiBold 20/26'),('Comment puis-je vous aider ?',14,'Corps • Inter Regular 16/24'),('Information et source',11,'Légende • Inter Regular 12/18')]):
    y=170+i*70;tx(57,y,txt,sz,NAVY,i<2);tx(57,y+sz+9,desc,10,MUTED)
rect(480,125,440,351,WHITE,12)
tx(498,141,'COMPOSANTS DE BASE',10,MUTED,True)
rect(498,167,196,48,YELLOW,24);tx(518,180,'Parler à CivIA',15,NAVY,True)
rect(707,167,195,48,NAVY,24);tx(728,180,'Consulter la source',12,WHITE,True)
rect(498,231,404,52,BG,12);tx(512,244,'Écrivez votre question…',13,MUTED)
rect(498,295,404,61,PALE,12);tx(512,306,'Démarches administratives',14,NAVY,True);tx(512,329,'Comprendre les procédures',11,MUTED)
para(498,374,404,'Grille de 8 px ; marges latérales 16 à 24 px ; rayons 12 à 16 px pour les cartes ; boutons de 48 px minimum ; icônes contour 24 px, trait 2 px.',12,MUTED)
end()

def ph(x,y,title):
    rect(x,y,260,357,INK,26);rect(x+7,y+7,246,343,WHITE,21);rect(x+95,y+13,70,5,INK,3);tx(x+17,y+30,title,11,NAVY,True)
    rect(x+184,y+26,31,22,PALE,10);tx(x+191,y+31,'FR',9,NAVY,True)
    c.setFillColor(col(PALE));c.circle(x+230,H-y-37,12,fill=1,stroke=0)
    c.setFillColor(col(NAVY));c.circle(x+230,H-y-33,3,fill=1,stroke=0);rect(x+224,y+37,12,7,NAVY,3)
    c.setFillColor(col(YELLOW));c.circle(x+239,H-y-46,3,fill=1,stroke=0)
def mini(x,y,w,h,fill,text,sub=None):
    rect(x,y,w,h,fill,9);tx(x+10,y+8,text,11,NAVY if fill!=NAVY else WHITE,True)
    if sub:tx(x+10,y+24,sub,9,MUTED if fill!=NAVY else WHITE)
bg(8,'07 / UI - parcours citoyen','Trois écrans essentiels','Maquettes de référence actualisées avec la direction graphique validée. Les informations affichées sont fictives.')
for x,title in [(45,'      CivIA'),(350,'‹ Assistant'),(655,'‹ Actualités vérifiées')]:ph(x,127,title)
mark(62,155,19)
rect(62,184,226,77,NAVY,12);tx(74,193,'Bonjour !',17,WHITE,True);tx(74,216,'Comment puis-je vous aider ?',10,WHITE)
rect(74,233,202,22,YELLOW,11);tx(111,235,'Parler à CivIA',11,NAVY,True)
mini(62,272,226,44,PALE,'Assistant intelligent','Posez toutes vos questions')
mini(62,323,226,44,BG,'Démarches administratives','Comprendre les procédures')
mini(62,374,226,44,BG,'Actualités vérifiées','S’informer sur la RDC')
tx(70,447,'Accueil     Discuter     Infos     Options',10,MUTED)
mini(367,184,226,45,BG,'Conversation citoyenne','Écrivez ou utilisez votre voix.')
mini(407,240,185,58,NAVY,'Je suis commerçante.','Quels documents préparer ?')
rect(367,307,226,80,PALE,11);tx(378,318,'CivIA',11,NAVY,True);para(378,336,205,'Je peux vous orienter. Dans quelle ville exercez-vous votre activité ?',10,INK);tx(378,368,'Écouter la réponse',9,NAVY,True)
rect(367,397,103,25,BG,10);tx(378,403,'Kinshasa',10,NAVY)
rect(478,397,114,25,BG,10);tx(489,403,'Autre ville',10,NAVY)
rect(367,433,226,31,BG,14);tx(376,441,'Écrivez votre question…',9,MUTED)
tx(672,183,'Des informations sourcées sur la RDC.',10,MUTED)
rect(672,208,226,27,BG,13);tx(685,215,'Rechercher une actualité',9,MUTED)
rect(672,245,226,96,PALE,9);tx(683,256,'EXEMPLE DE CONTENU',9,NAVY,True);tx(683,277,'Titre de l’actualité',12,NAVY,True);tx(683,299,'Source • date de publication',9,MUTED);tx(683,318,'Lire la source originale',10,NAVY,True)
mini(672,350,226,58,BG,'Titre d’un communiqué','Institution source • Date')
rect(672,420,226,30,NAVY,15);tx(710,428,'En parler avec CivIA',10,WHITE,True)
end()

bg(9,'08 / Mise en œuvre','Accessibilité, confiance et intégration','La charte est un référentiel de conception : chaque fonctionnalité reste soumise à validation technique et institutionnelle.')
card(40,125,425,105,'Langues et voix','Français, lingala, kiswahili, tshiluba, kikongo et anglais. Prévoir choix de langue visible, transcription, lecture audio et contrôle du volume.')
card(485,125,435,105,'Accessibilité','Contraste cible WCAG AA, corps 16 px, zones tactiles ≥ 44 px, navigation clavier et lecteur d’écran, libellés en plus des couleurs.')
card(40,245,425,105,'Sources et transparence','Afficher l’institution, le lien d’origine et la date de mise à jour. Distinguer les réponses IA des contenus validés ; signaler les informations manquantes.')
card(485,245,435,105,'Modes clair et sombre','Clair : blanc / #F1F4F8. Sombre : #0B1829, cartes #172638, texte blanc. Conserver les accents et vérifier les contrastes.')
rect(40,365,880,108,NAVY,12);tx(56,380,'Remise au développeur',15,WHITE,True)
para(56,406,846,'Intégrer les couleurs en variables, les polices Manrope / Inter, les composants réutilisables et les états normal, actif, focus, désactivé, erreur et chargement. Prévoir des ressources SVG/PNG du logo validé, des variantes clair/sombre et une icône exportée à toutes les tailles requises. Valider les ressources de marque et les parcours avant publication.',12,WHITE)
end()
c.save()
