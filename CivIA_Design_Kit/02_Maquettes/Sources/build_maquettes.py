from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from math import sin,cos,pi

W,H=1120,740
N='#003B73'; B='#007FFF'; Y='#F7D618'; R='#CE1021'; INK='#172638'; GRAY='#526983'; BG='#F1F4F8'; DARK='#0B1829'
for a,b in [('Regular','Regular'),('Bold','Bold')]:
    pdfmetrics.registerFont(TTFont(a,f'/usr/share/fonts/truetype/noto/NotoSans-{b}.ttf'))
c=canvas.Canvas('output/pdf/CivIA_Maquettes_clair_sombre_v1.1.pdf',pagesize=(W,H))
c.setTitle('CivIA | Maquettes détaillées - clair et sombre')
LIGHT=dict(bg='#FFFFFF',surface='#F1F4F8',secondary='#E7F0FA',text=INK,muted=GRAY,heading=N,border='#D9E3EF',link=N,primary=N,onprimary='#FFFFFF')
NIGHT=dict(bg=DARK,surface='#172638',secondary='#203D60',text='#F4F7FB',muted='#B5C7DA',heading='#F4F7FB',border='#31465E',link='#8AC7FF',primary='#007FFF',onprimary='#071D35')
def rect(x,y,w,h,color,r=0,stroke=None):
    c.setFillColor(HexColor(color));c.setStrokeColor(HexColor(stroke or color))
    c.setLineWidth(.8)
    if r:c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=bool(stroke))
    else:c.rect(x,H-y-h,w,h,fill=1,stroke=bool(stroke))
def text(x,y,s,size=12,color=INK,bold=False):
    c.setFont('Bold' if bold else 'Regular',size);c.setFillColor(HexColor(color));c.drawString(x,H-y-size,s)
def center(x,y,w,s,size=12,color=INK,bold=False):
    text(x+(w-pdfmetrics.stringWidth(s,'Bold' if bold else 'Regular',size))/2,y,s,size,color,bold)
def p(x,y,w,s,size=12,color=INK,bold=False):
    a=Paragraph(s,ParagraphStyle('x',fontName='Bold' if bold else 'Regular',fontSize=size,leading=size*1.36,textColor=HexColor(color)))
    _,h=a.wrap(w,1000);a.drawOn(c,x,H-y-h);return h
def line(x1,y1,x2,y2,color,weight=1.5):
    c.setStrokeColor(HexColor(color));c.setLineWidth(weight);c.setLineCap(1);c.line(x1,H-y1,x2,H-y2)
def circle(x,y,r,color,stroke=None):
    c.setFillColor(HexColor(color));c.setStrokeColor(HexColor(stroke or color));c.circle(x,H-y,r,fill=1,stroke=bool(stroke))
def icon(x,y,name,color):
    # 20px line icons, consistent thin strokes
    if name=='mic':
        rect(x+6,y+1,8,12,color,4);line(x+3,y+9,x+3,y+14,color);line(x+17,y+9,x+17,y+14,color);line(x+3,y+14,x+10,y+18,color);line(x+10,y+18,x+17,y+14,color);line(x+10,y+18,x+10,y+21,color)
    elif name=='home':
        line(x+2,y+9,x+10,y+2,color);line(x+10,y+2,x+18,y+9,color);line(x+5,y+8,x+5,y+19,color);line(x+15,y+8,x+15,y+19,color);line(x+5,y+19,x+15,y+19,color)
    elif name=='chat':
        c.setStrokeColor(HexColor(color));c.setLineWidth(1.5);c.roundRect(x+2,H-y-16,16,13,3,fill=0,stroke=1);line(x+5,y+16,x+4,y+20,color);line(x+4,y+20,x+10,y+16,color)
    elif name=='news' or name=='doc':
        c.setStrokeColor(HexColor(color));c.setLineWidth(1.5);c.roundRect(x+3,H-y-19,14,17,2,fill=0,stroke=1)
        for a in [7,11,15]:line(x+6,y+a,x+14,y+a,color,1.2)
    elif name=='gear':
        c.setStrokeColor(HexColor(color));c.setLineWidth(1.6);c.circle(x+10,H-y-10,6,stroke=1,fill=0);c.circle(x+10,H-y-10,2,stroke=1,fill=0)
        for a in range(0,360,60):line(x+10+7*cos(a*pi/180),y+10+7*sin(a*pi/180),x+10+9*cos(a*pi/180),y+10+9*sin(a*pi/180),color)
    elif name=='search':
        c.setStrokeColor(HexColor(color));c.setLineWidth(1.6);c.circle(x+8,H-y-8,5,stroke=1,fill=0);line(x+12,y+12,x+18,y+18,color)
    elif name=='check':
        line(x+3,y+10,x+8,y+15,color,2);line(x+8,y+15,x+18,y+4,color,2)
    elif name=='send':
        line(x+2,y+2,x+18,y+10,color);line(x+18,y+10,x+2,y+18,color);line(x+2,y+18,x+6,y+10,color);line(x+6,y+10,x+2,y+2,color)
    elif name=='audio':
        line(x+2,y+8,x+6,y+8,color);line(x+6,y+8,x+11,y+3,color);line(x+11,y+3,x+11,y+17,color);line(x+11,y+17,x+6,y+12,color);line(x+6,y+12,x+2,y+12,color);line(x+2,y+12,x+2,y+8,color);line(x+14,y+6,x+17,y+10,color);line(x+17,y+10,x+14,y+14,color)
def brand(x,y,T):
    # small, faithful geometric rendition of the selected mark
    rect(x,y,27,25,N,7);line(x+5,y+24,x+3,y+29,N,3)
    for a,b,d,e in [(6,19,12,13),(12,13,21,13),(12,13,12,6),(15,13,21,5)]:line(x+a,y+b,x+d,y+e,Y,1.5)
    for a,b in [(6,19),(12,6),(21,13),(21,5)]:circle(x+a,y+b,2.2,Y);circle(x+a,y+b,1.0,N)
    cx,cy=x+43,y+12
    c.setStrokeColor(HexColor(T['heading']));c.setLineWidth(3.2);c.arc(cx-9,H-(cy+9),cx+9,H-(cy-9),42,276)
    c.setFillColor(HexColor(R));needle=c.beginPath();needle.moveTo(cx+5,H-(cy-5));needle.lineTo(cx+1,H-(cy+1));needle.lineTo(cx-5,H-(cy+5));needle.lineTo(cx-1,H-(cy-1));needle.close();c.drawPath(needle,fill=1,stroke=0)
    text(x+55,y-1,'iv',21,T['heading'],True)
    text(x+55+pdfmetrics.stringWidth('iv','Bold',21),y-1,'IA',21,Y,True)
def shell(x,T,title,tab='Accueil',nav=True,home=False):
    y=120
    rect(x-5,y-5,326,592,INK,32);rect(x,y,316,582,T['bg'],27)
    text(x+22,y+13,'09:41',10,T['text'],True);rect(x+124,y+15,67,5,T['text'],3);text(x+257,y+13,'●  ▰',10,T['text'])
    if home:brand(x+18,y+42,T)
    else:
        line(x+19,y+54,x+11,y+62,T['heading'],2);line(x+11,y+62,x+19,y+70,T['heading'],2)
        size=17
        while pdfmetrics.stringWidth(title,'Bold',size)>166:size-=.5
        text(x+31,y+48,title,size,T['heading'],True)
    rect(x+207,y+44,49,27,T['surface'],13);center(x+207,y+50,43,'FR',10,T['heading'],True)
    line(x+243,y+55,x+247,y+59,T['muted'],1.2);line(x+247,y+59,x+251,y+55,T['muted'],1.2)
    circle(x+280,y+57.5,16,T['secondary'],T['border'])
    circle(x+280,y+53,4,T['heading'])
    rect(x+272,y+59,16,8,T['heading'],4)
    circle(x+292,y+68,4.4,Y,T['bg'])
    if nav:
        line(x+14,y+513,x+302,y+513,T['border'],.7)
        for i,(label,sym) in enumerate([('Accueil','home'),('Discuter','chat'),('Infos','news'),('Options','gear')]):
            xx=x+17+i*72;colored=T['link'] if label==tab else T['muted']
            if label==tab:rect(xx+15,y+520,42,24,T['secondary'],11)
            icon(xx+26,y+522,sym,colored);center(xx,y+549,72,label,9,colored,label==tab)
    rect(x+108,y+570,100,4,T['text'],2)
    return x+17,y+87
def button(x,y,w,label,T,style='primary',sym=None):
    color=Y if style=='voice' else T['primary'] if style=='primary' else T['surface'];fg=N if style=='voice' else T['onprimary'] if style=='primary' else T['heading']
    rect(x,y,w,39,color,15)
    if sym:icon(x+12,y+9,sym,fg);center(x+20,y+10,w-22,label,12,fg,True)
    else:center(x,y+10,w,label,12,fg,True)
def tile(x,y,w,title,sub,T,sym='doc',active=False):
    rect(x,y,w,57,T['secondary'] if active else T['surface'],11);rect(x+10,y+10,35,35,T['bg'],8);icon(x+17,y+17,sym,T['link'])
    text(x+54,y+10,title,12,T['heading'],True);text(x+54,y+28,sub,10,T['muted']);text(x+w-20,y+17,'›',16,T['heading'],True)
def navpage(n,title,sub,notes):
    rect(0,0,W,H,'#EDF2F7');rect(0,0,W,6,N);rect(0,6,130,4,Y)
    text(32,24,'CivIA   /   DESIGN SYSTEM   /   MAQUETTES MOBILES',10,GRAY,True)
    text(32,43,title,29,N,True);p(33,81,1010,sub,12,GRAY)
    text(75,104,'MODE CLAIR',10,N,True);text(430,104,'MODE SOMBRE',10,N,True)
    rect(774,120,314,582,'#FFFFFF',20)
    text(793,143,'INTENTIONS UX',11,N,True)
    yy=173
    for title,body in notes:
        rect(793,yy+4,5,18,Y,2);text(806,yy,title,14,N,True)
        h=p(806,yy+23,261,body,12,GRAY);yy+=h+48
    text(793,674,'Concept non officiel · Contenus illustratifs',9,GRAY)
    text(33,718,'CivIA  /  Complément à la charte graphique v1.1  /  19.11.2026',9,GRAY)
    text(1060,718,f'{n:02d}/07',9,GRAY,True)
def draw_pair(fn):
    fn(60,LIGHT);fn(420,NIGHT);c.showPage()

navpage(1,'Accueil · Le point d’entrée citoyen','Accès direct à la voix, à l’assistant et aux grandes familles de services.',[
('Priorité au dialogue','La carte de bienvenue met en avant la question ouverte et l’action vocale, identifiable immédiatement.'),
('Navigation stable','Quatre entrées : Accueil, Discuter, Infos et Options, identiques dans les deux thèmes.'),
('Langue et compte','Sélecteur de langue et avatar du compte connecté côte à côte. Le repère jaune indique la session active.'),
('Couleurs','Les surfaces sont inversées en mode sombre ; le jaune reste l’accent de l’action vocale.')])
def home(x,T):
    a,y=shell(x,T,'',home=True);w=282
    rect(a,y,w,126,N if T is LIGHT else '#203D60',15)
    text(a+15,y+14,'BIENVENUE',10,'#D0DFF0',True);text(a+15,y+30,'Bonjour !',25,'#FFFFFF',True);text(a+15,y+65,'Comment puis-je vous aider ?',13,'#FFFFFF');button(a+13,y+84,w-26,'Parler à CivIA',T,'voice','mic')
    text(a,y+143,'QUE SOUHAITEZ-VOUS FAIRE ?',10,T['muted'],True)
    tile(a,y+163,w,'Assistant intelligent','Posez toutes vos questions',T,'chat',True)
    tile(a,y+228,w,'Démarches administratives','Comprendre les procédures',T,'doc')
    tile(a,y+293,w,'Actualités vérifiées','S’informer sur la RDC',T,'news')
    text(a,y+366,'LE NUMÉRIQUE, DANS VOTRE LANGUE.',9,T['muted'],True)
draw_pair(home)

navpage(2,'Assistant · Conversation citoyenne','Une réponse contextualisée, avec interaction textuelle et vocale.',[
('Conversation naturelle','La bulle utilisateur et la réponse CivIA se distinguent sans s’appuyer uniquement sur la couleur.'),
('Clarification','L’assistant demande la localité ou un détail utile avant de présenter une procédure.'),
('Voix et texte','Lecture audio de la réponse, transcription et saisie manuelle restent accessibles.'),
('Fiabilité','Un avertissement discret et un accès aux sources évitent de présenter l’IA comme une autorité administrative.')])
def chat(x,T):
    a,y=shell(x,T,'Assistant','Discuter');w=282
    rect(a,y,w,42,T['surface'],10);text(a+12,y+7,'Conversation citoyenne',12,T['heading'],True);text(a+12,y+23,'Écrivez ou utilisez votre voix.',10,T['muted'])
    rect(a+46,y+56,w-46,74,N if T is LIGHT else '#24486D',13)
    p(a+59,y+69,w-72,'Je suis commerçante.<br/>Quels documents dois-je préparer ?',12,'#FFFFFF')
    rect(a,y+145,w,137,T['secondary'],13);text(a+13,y+158,'CivIA',12,T['heading'],True)
    p(a+13,y+180,w-26,'Je peux vous orienter. Pour vous donner une réponse adaptée, dans quelle ville exercez-vous votre activité ?',13,T['text'])
    icon(a+13,y+249,'audio',T['link']);text(a+40,y+251,'Écouter la réponse',11,T['link'],True)
    for xx,wid,lab in [(a,130,'Kinshasa'),(a+140,142,'Autre ville')]:
        rect(xx,y+296,wid,34,T['surface'],16,T['border']);center(xx,y+304,wid,lab,11,T['link'],True)
    rect(a,y+350,226,43,T['surface'],19);text(a+11,y+363,'Écrivez votre question…',11,T['muted'])
    rect(a+237,y+350,45,43,Y,21);icon(a+249,y+360,'mic',N)
    center(a,y+401,w,'CivIA peut se tromper. Vérifiez les sources.',8,T['muted'])
draw_pair(chat)

navpage(3,'Démarches · Catalogue des services','Un classement thématique facilite la recherche sans connaître le nom exact d’une institution.',[
('Recherche simple','Permettre des mots courants, le nom du document ou le nom du service.'),
('Catégories compréhensibles','Présenter des familles de démarches plutôt que des structures administratives difficiles à identifier.'),
('Aucune donnée imposée','La localité sert uniquement à préciser les informations lorsque la procédure varie.'),
('Accès au chatbot','Le citoyen peut revenir à l’assistant pour préciser sa demande.')])
def catalog(x,T):
    a,y=shell(x,T,'Démarches','Accueil');w=282
    text(a,y,'Trouvez votre démarche',16,T['heading'],True)
    p(a,y+25,w,'Découvrez les services par catégorie.',11,T['muted'])
    rect(a,y+48,w,39,T['surface'],14);icon(a+10,y+58,'search',T['muted']);text(a+38,y+61,'Rechercher une démarche',11,T['muted'])
    for i,(title,sub) in enumerate([('État civil','Naissance, mariage, décès'),('Identité et voyage','Documents et déplacements'),('Entreprises et activités','Formalités économiques'),('Justice et droits','Démarches et orientation'),('Fiscalité et services','Informations et obligations')]):
        tile(a,y+100+i*60,w,title,sub,T,'doc')
    text(a,y+405,'Vous hésitez ? Demandez à CivIA.',11,T['link'],True)
draw_pair(catalog)

navpage(4,'Fiche de démarche · Guide étape par étape','Une fiche structurée pour présenter les éléments à vérifier avant d’entreprendre une démarche.',[
('Information à confirmer','Chaque fiche précise la source et la date de mise à jour ; aucun tarif, délai ou document requis n’est inventé.'),
('Structure répétable','Les mêmes rubriques s’appliquent aux différentes démarches, ce qui facilite la lecture et la maintenance.'),
('Actions pertinentes','Ouverture de la source, écoute et consultation du chatbot sont accessibles après la fiche.'),
('Confiance','Si une information manque, le signaler clairement et orienter vers le service compétent.')])
def detail(x,T):
    a,y=shell(x,T,'Fiche de démarche','Accueil');w=282
    rect(a,y,w,75,T['secondary'],12);text(a+12,y+9,'EXEMPLE DE FICHE',9,T['muted'],True);text(a+12,y+25,'Acte de naissance',19,T['heading'],True);text(a+12,y+53,'Informations à confirmer',10,T['muted'])
    for i,(n,title,sub) in enumerate([('01','À qui s’adresser ?','Service compétent à identifier.'),('02','Documents nécessaires','Liste à confirmer auprès du service.'),('03','Étapes de la démarche','Consulter la procédure applicable.'),('04','Coût et délai','À vérifier dans la source officielle.')]):
        yy=y+88+i*59;rect(a,yy,w,50,T['surface'],10);rect(a+9,yy+9,31,31,T['secondary'],8);center(a+9,yy+17,31,n,10,T['link'],True);text(a+50,yy+7,title,12,T['heading'],True);text(a+50,yy+26,sub,9,T['muted'])
    button(a,y+335,w,'Consulter la source',T)
    text(a,y+387,'Poser une question à CivIA  ›',11,T['link'],True)
draw_pair(detail)

navpage(5,'Actualités · Information publique','Un espace de lecture qui donne la priorité aux informations sourcées.',[
('Origine visible','Le nom du média ou de l’institution et la date accompagnent chaque publication.'),
('Badge de vérification','Le badge ne doit s’afficher qu’après une procédure de vérification effective.'),
('Sources externes','La consultation de l’article original reste disponible pour le citoyen.'),
('Explication par l’IA','L’action « En parler avec CivIA » ouvre une conversation contextualisée, distincte de la source.')])
def news(x,T):
    a,y=shell(x,T,'Actualités vérifiées','Infos');w=282
    text(a,y,'Des informations sourcées sur la RDC.',11,T['muted'])
    rect(a,y+26,w,39,T['surface'],14);icon(a+10,y+36,'search',T['muted']);text(a+37,y+39,'Rechercher une actualité',11,T['muted'])
    rect(a,y+77,w,200,T['surface'],12)
    rect(a+9,y+86,w-18,66,T['secondary'],8);text(a+20,y+95,'EXEMPLE DE CONTENU',9,T['heading'],True);rect(a+20,y+115,45,25,T['bg'],4);icon(a+31,y+117,'news',T['heading'])
    for j,ww in enumerate([133,155,110]):rect(a+78,y+116+j*8,ww,4,T['muted'],2)
    circle(a+20,y+166,8,Y);icon(a+10,y+156,'check',N);text(a+34,y+158,'Badge après vérification',10,T['heading'],True)
    text(a+12,y+181,'Titre de l’actualité',15,T['heading'],True);text(a+12,y+205,'Média source • Date de publication',10,T['muted']);text(a+12,y+238,'Lire la source originale  ›',11,T['link'],True)
    rect(a,y+289,w,64,T['surface'],11);text(a+12,y+297,'INFORMATION PUBLIQUE',9,T['muted'],True);text(a+12,y+313,'Titre d’un communiqué',12,T['heading'],True);text(a+12,y+331,'Institution source • Date',10,T['muted'])
    button(a,y+367,w,'En parler avec CivIA',T)
draw_pair(news)

navpage(6,'Options · Apparence et langues','Un écran de réglages qui rend le choix du thème et de la langue immédiatement compréhensible.',[
('Trois modes','Clair, sombre et automatique (selon le système). Enregistrer le choix de l’utilisateur.'),
('Sélection visible','La sélection utilise un contour et un indicateur, en plus de sa couleur.'),
('Langues nationales','Français, lingala, kiswahili, tshiluba, kikongo et anglais ; déploiement selon les capacités vérifiées.'),
('Audio et confidentialité','Proposer des réglages de voix et une information claire sur le traitement des données.')])
def settings(x,T):
    a,y=shell(x,T,'Options','Options');w=282
    text(a,y,'Apparence',16,T['heading'],True)
    for i,(lab,preview,selected) in enumerate([('Clair','#FFFFFF',T is LIGHT),('Sombre',DARK,T is NIGHT),('Auto','#7E95AA',False)]):
        xx=a+i*96;rect(xx,y+29,90,70,T['surface'],9,T['link'] if selected else T['border']);rect(xx+9,y+36,72,31,preview,6,T['border']);rect(xx+14,y+42,28,4,N if i==0 else '#D4E4F3',2);rect(xx+14,y+49,48,5,'#A9C5E2',2)
        center(xx,y+74,90,lab,10,T['heading'],selected)
        if selected:circle(xx+79,y+38,6,Y)
    text(a,y+114,'Langue',16,T['heading'],True)
    for i,lab in enumerate(['Français','Lingala','Kiswahili','Tshiluba','Kikongo','English']):
        yy=y+143+i*31;rect(a,yy,w,27,T['secondary'] if i==0 else T['surface'],7);text(a+11,yy+5,lab,11,T['text'],i==0);circle(a+w-16,yy+13,6,T['bg'],T['link']); 
        if i==0:circle(a+w-16,yy+13,3,T['link'])
    text(a,y+341,'Préférences',13,T['heading'],True)
    rect(a,y+366,w,29,T['surface'],7);text(a+10,y+372,'Voix et lecture audio',11,T['text']);text(a+w-20,y+369,'›',15,T['heading'],True)
    rect(a,y+397,w,27,T['surface'],7);text(a+10,y+402,'Confidentialité',11,T['text']);text(a+w-20,y+399,'›',15,T['heading'],True)
draw_pair(settings)

rect(0,0,W,H,'#EDF2F7');rect(0,0,W,7,N);rect(0,7,130,4,Y)
text(33,25,'CivIA / SPÉCIFICATIONS D’INTÉGRATION',10,GRAY,True);text(33,46,'Les deux thèmes, un seul système',30,N,True)
p(33,89,1050,'Associer les composants à des couleurs fonctionnelles. Les valeurs sont proposées pour la mise en œuvre du design system.',13,GRAY)
rect(33,130,1054,356,'#FFFFFF',15)
for x,lab in [(55,'RÔLE'),(420,'MODE CLAIR'),(750,'MODE SOMBRE')]:text(x,151,lab,11,N,True)
for i,(lab,key) in enumerate([('Fond de l’écran','bg'),('Carte et champ','surface'),('Carte sélectionnée / réponse IA','secondary'),('Texte principal','text'),('Texte secondaire','muted'),('Titres','heading'),('Liens et focus','link'),('Action principale','primary')]):
    yy=182+i*35
    line(55,yy+29,1060,yy+29,'#DCE5EE',.6);text(55,yy+3,lab,12,INK)
    for xx,T in [(420,LIGHT),(750,NIGHT)]:
        rect(xx,yy,60,23,T[key],5,'#D9E3EF');text(xx+75,yy+3,T[key],12,INK,True)
rect(33,507,515,162,N,14);text(53,522,'Accent constant : jaune #F7D618',15,'#FFFFFF',True);p(53,551,474,'Utiliser le jaune pour l’action vocale, certains repères et la partie IA du logo de référence. Associer les boutons jaunes à un texte bleu foncé. Le rouge #CE1021 reste dédié à l’aiguille du logo et aux alertes, accompagnées d’un libellé.',12,'#FFFFFF')
rect(568,507,519,162,'#FFFFFF',14);text(588,522,'Règles de production',15,N,True);p(588,551,474,'Typographies cibles : Manrope et Inter. Grille 8 px, corps 16 px, zone tactile minimale 44 px. Vérifier les contrastes, le redimensionnement des textes, les libellés accessibles et les états interactifs sur chaque écran. Les écrans présentés sont des concepts non fonctionnels.',12,GRAY)
text(33,718,'CivIA / Complément à la charte graphique v1.1 / 19.11.2026',9,GRAY);text(1060,718,'07/07',9,GRAY,True)
c.showPage();c.save()
