"""Whisper mis-hearings of medical terms -> correct spelling (UK). Applied word-wise, case-preserving."""
import re
WORDS = {
"astylcholine":"acetylcholine","aestylcholine":"acetylcholine","bupivacane":"bupivacaine","bupivocane":"bupivacaine","bupivocaine":"bupivacaine","bububbivocaine":"bupivacaine","pivocaine":"bupivacaine",
"atrocurium":"atracurium","cis-atrocurium":"cis-atracurium","succcemethonium":"suxamethonium","succimaphonium":"suxamethonium","succymethonium":"suxamethonium","succimethonium":"suxamethonium","succimathenium":"suxamethonium","succcemethanium":"suxamethonium",
"tornocate":"tourniquet","tornocase":"tourniquet","tornocay":"tourniquet","isofluorine":"isoflurane","isofluorane":"isoflurane","desfluorine":"desflurane","desfluorane":"desflurane","cevafluorane":"sevoflurane","cevofluorine":"sevoflurane","sivafluorine":"sevoflurane","enfluorine":"enflurane","fluorane":"flurane","halethane":"halothane",
"vasodilitation":"vasodilatation","vasodilotation":"vasodilatation","intraplural":"intrapleural","pneumotacograph":"pneumotachograph","pneumotacographs":"pneumotachographs","trideminal":"trigeminal","remifentanyl":"remifentanil","remyfentinal":"remifentanil","remyphentonyl":"remifentanil","alfentanyl":"alfentanil",
"ionotropes":"inotropes","ionotropic":"inotropic","phenotone":"phenytoin","fenetoin":"phenytoin","fenetone":"phenytoin","crycothyroidotomy":"cricothyroidotomy","crycothyroid":"cricothyroid","crycoid":"cricoid","cryoid":"cricoid","crycord":"cricoid","nitroproside":"nitroprusside","anti-arithmic":"antiarrhythmic","errithmiers":"arrhythmias",
"metaclopromide":"metoclopramide","schemic":"ischaemic","trachia":"trachea","viver":"viva","vivor":"viva","viather":"viva","structuralizomers":"structural isomers","cordal":"chordal","superventricular":"supraventricular","syncopy":"syncope","interscaling":"interscalene",
"larynxoscopy":"laryngoscopy","laryngeoscopy":"laryngoscopy","intusception":"intussusception","bradicardia":"bradycardia","manatol":"mannitol","manitol":"mannitol","atroventricular":"atrioventricular","atio-ventricular":"atrioventricular","diothermia":"diathermy","diothermy":"diathermy",
"anasthesia":"anaesthesia","macardial":"myocardial","mycardial":"myocardial","macardium":"myocardium","markardium":"myocardium","propifol":"propofol","prophefall":"propofol","hypocholemia":"hypokalaemia","hypochalemia":"hypokalaemia","hyperchalemia":"hyperkalaemia","anti-coragulation":"anticoagulation",
"adrenaceptors":"adrenoceptors","ropivacane":"ropivacaine","frenic":"phrenic","alkylosis":"alkalosis","debutamine":"dobutamine","hypocapnea":"hypocapnia","heprin":"heparin","self-anile":"Seldinger","zorber":"absorber","lignicane":"lignocaine","lignacane":"lignocaine","lidokae":"lidocaine",
"intratheracic":"intrathoracic","non-steeroidal":"non-steroidal","sternosis":"stenosis","willerbrand":"Willebrand","lumberplexus":"lumbar plexus","spino-thelamic":"spinothalamic","sametidine":"cimetidine","automidate":"etomidate","atomidate":"etomidate","amioderone":"amiodarone",
"intracular":"intraocular","hypotherlamic":"hypothalamic","trigazone":"trigone","fatembolism":"fat embolism","medazalam":"midazolam","medazolam":"midazolam","dansatron":"ondansetron","hyperpirexia":"hyperpyrexia","hemolosis":"haemolysis","colangitis":"cholangitis","phyocromocytoma":"phaeochromocytoma","feocromocytoma":"phaeochromocytoma",
"retralental":"retrolental","myithenic":"myasthenic","myisthenia":"myasthenia","colonergic":"cholinergic","cronotropy":"chronotropy","rockuronium":"rocuronium","dichrotic":"dicrotic","thiroglobulin":"thyroglobulin","sivafluorane":"sevoflurane","tonsulaectomy":"tonsillectomy","broncuscope":"bronchoscope","bronchuscope":"bronchoscope","broncus":"bronchus",
"electrolite":"electrolyte","danaperoid":"danaparoid","milimoles":"millimoles","dantraline":"dantrolene","butylcholineasterase":"butyrylcholinesterase","parasthesia":"paraesthesia","parathesia":"paraesthesia","renitidine":"ranitidine","rhenitidine":"ranitidine","emeprazole":"omeprazole",
"glycopyralate":"glycopyrrolate","pre-gablin":"pregabalin","nymodopene":"nimodipine","neuroaxial":"neuraxial","atreasia":"atresia","hypocsia":"hypoxia","post-dueral":"post-dural","dialisate":"dialysate","adema":"oedema","feochromocytoma":"phaeochromocytoma","musculic":"muscarinic",
"anisitists":"anaesthetists","entral":"enteral","unbalycal":"umbilical","obespecions":"obese patients","atropes":"hoists","bradicardia":"bradycardia","asistally":"asystole","hypercatnea":"hypercapnia","luringospasm":"laryngospasm","splagnic":"splanchnic","vazodilatation":"vasodilatation","anti-ametic":"anti-emetic","sucral":"sucral","aclorhydra":"achlorhydria","colycystokinin":"cholecystokinin","aminophilin":"aminophylline","ant-assids":"antacids","vasolateral":"basolateral","anterum":"antrum","chime":"chyme",
"hippatic":"hepatic","empireema":"empyema","plurra":"pleura","pluror":"pleura","sterniclider":"sternocleidomastoid","sternoclider":"sternocleidomastoid","cardic":"cardiac","alveola":"alveolar","hypoverlemia":"hypovolaemia",
"dysrhythmias":"dysrhythmias","coander":"Coanda","lordannazine":"laudanosine","desolita":"decilitre","cyclecell":"sickle cell",
}
PHRASES = [
 (r"\bcalm dioxide\b","carbon dioxide"),(r"\bchondioxide\b","carbon dioxide"),(r"\bentitled (carbon|calm) dioxide\b","end-tidal carbon dioxide"),(r"\bend tidal\b","end-tidal"),
 (r"\bOscar\b","OSCE"),(r"\bthe Viver\b","the viva"),(r"\bsucral fate\b","sucralfate"),(r"\bmisop prostil\b","misoprostol"),(r"\bcatholic phase\b","cephalic phase"),
 (r"\bmusculic\b","muscarinic"),(r"\bpackcrine\b","parietal"),(r"\bO-B's patients\b","Obese patients"),(r"\bObes patients\b","Obese patients"),(r"\bObest patients\b","Obese patients"),
 (r"\ba beast patient's\b","obese patients"),(r"\bthe B for\b","be for"),(r"\bparasitomal\b","paracetamol"),(r"\bconary heart\b","coronary heart"),(r"\bstiato hepatitis\b","steatohepatitis"),
 (r"\bvenothrombombolic\b","venous thromboembolic"),(r"\bhyperliperipidemia\b","hyperlipidaemia"),(r"\ba spiritory\b","respiratory"),(r"\bnon-obes\b","non-obese"),(r"\bTrandelenberg\b","Trendelenburg"),(r"\bLaproscopic\b","Laparoscopic"),
 (r"\bintrapiritoneally\b","intraperitoneally"),(r"\bpair like\b","pear-like"),(r"\bhyper-capnea\b","hypercapnia"),(r"\bfractionated heparin\b","low molecular weight heparin"),(r"\bfractionized heparin\b","low molecular weight heparin"),(r"\bArmed boards\b","Arm boards"),(r"\bpoor freer\b","porphyria"),(r"\breversibly brown to\b","reversibly bound to"),(r"\bmiles per minute per kilo\b","mL per minute per kilo"),(r"\bmils per kilo\b","mL per kilo"),(r"\bin fusion\b","infusion"),(r"\bMost sensitive half-life\b","Context-sensitive half-life"),(r"\bfamiliar to all any statistics\b","familiar to all anaesthetists"),(r"\bhepatic ancophyllopathy\b","hepatic encephalopathy"),(r"\bsodium iron\b","sodium ion"),(r"\bhydrogen iron\b","hydrogen ion"),
 (r"\bTricio a Zoffegyol\b","tracheo-oesophageal"),(r"\bZoffegyolatresia\b","oesophageal atresia"),(r"\bdiabetes in sypedus\b","diabetes insipidus"),(r"\bthio pentone\b","thiopentone"),
]
_W = re.compile(r"[A-Za-z][A-Za-z'-]+")
def _case(src, dst):
    if src.isupper() and len(src) > 1: return dst.upper()
    if src[0].isupper(): return dst[0].upper() + dst[1:]
    return dst
def fix(text):
    for pat, rep in PHRASES:
        text = re.sub(pat, lambda m: _case(m.group(0), rep) if not rep[0].isupper() else rep, text, flags=re.I)
    return _W.sub(lambda m: _case(m.group(0), WORDS[m.group(0).lower()]) if m.group(0).lower() in WORDS else m.group(0), text)
