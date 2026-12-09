"""Build the reviewed source catalogue and SQL import; never invent missing chapters.
The prose below is editorial extraction, not an automatic name/keyword parser.
Run from anywhere: python3 scripts/build_source_library.py
"""
from pathlib import Path
import hashlib
import json
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
MAIN='curse-of-isekai';BY='becoming-you';PM='possessed-mind';MIKU='miku-reborn';SPIN='spinoffs';BELONG='belong-to-you'
SOURCES={
 'isekai':{'file':'the-curse-of-isekai.txt','title':'The Curse of Isekai','coverage':'Third edition: complete supplied text, Prologue, Chapters 1–14, character/dimension/lore guides and Epilogue.','status':'Complete supplied novel'},
 'becoming':{'file':'becoming-you-a-curse-of-isekai-story.txt','title':'Becoming You: A Curse of Isekai Story','coverage':'First-edition excerpt: Prologue and Chapters 1–4; stops during the first conversation in the mind realm.','status':'Partial manuscript'},
 'possessed':{'file':'possessed-mind-a-curse-of-isekai-story.txt','title':'Possessed Mind: A Curse of Isekai Story','coverage':'First-edition excerpt: Chapters 1–3; Chapter 3 ends shortly after arrival at the sisters’ home.','status':'Partial manuscript'},
 'miku':{'file':'hatsune-miku-reborn.txt','title':'Hatsune Miku: Reborn','coverage':'First-edition excerpt: Chapters 1–2; stops during the bakery confrontation, before the android is completed.','status':'Partial manuscript'},
 'reference':{'file':'Weebokage Cinematic Universe Master Reference.txt','title':'WCU Master Reference & Entry Guide','coverage':'Complete supplied reference: project descriptions I–IV and power-scaling index V. Describes some later/planned developments not present in the novel excerpts.','status':'Author reference'},
 'cover':{'file':'The Curse of Isekai Possessed Mind.jpg','title':'Possessed Mind supplied cover illustration','coverage':'Original image inspected visually. Associated with Possessed Mind by its supplied filename; not assigned as a solo character portrait.','status':'Cover artwork'},
}
for source in SOURCES.values():
 data=(ROOT/'sources'/source['file']).read_bytes();source['sha256']=hashlib.sha256(data).hexdigest();source['bytes']=len(data)
entries=[]
def add(slug,title,cat,stories,code,subtitle,summary,info,sections,refs,aliases=(),image=''):
 citations=[f"{SOURCES[key]['title']} — {where} ({SOURCES[key]['file']})." for key,where in refs]
 entries.append(dict(slug=slug,title=title,aliases=list(aliases),category=cat,stories=stories,universeCode=code,subtitle=subtitle,image=image,infobox=info,summary=summary,sections=[dict(heading=h,content=c) for h,c in sections]+[dict(heading='Sources & continuity',content='\n'.join(citations))],sourceRefs=[dict(source=k,locator=w) for k,w in refs]))
# Main narrative: distinguish the living traveller, his inner souls and later variants.
add('rohan-nakamura','Rohan Nakamura','character',[MAIN,BY],'Prime / Home-Dimension','Medical assistant, dimensional traveller and surviving soul',
 'Rohan Nakamura is the twenty-year-old protagonist of The Curse of Isekai. A medical assistant living in Osaka, he is displaced into Yamato and struggles to control a glowing blue Cursed Eye while searching for a way home to his mother.',
 {'Age':'20 at the start of The Curse of Isekai','Origin':'Osaka, Home-Dimension (2019)','Occupation':'Medical assistant at a Kobe hospital','Family':'Unnamed father and mother','Soul companions':'Gyaku and Batsu','Status':'Fatally stabbed by Nohar; his soul subsequently appears to Lyra'},
 [('Departure and companions','Rohan enters Gureisu’s home in Naniwa, confronts the Red Army and meets Batsu during a stopped-time encounter. In the Ruined-Dimension, Kurayami Ayato trains him for two weeks. Rohan later returns to Yamato, recruits Daichi Issei, Mitsuhiro Einosuke and Yue Ming, and seeks to help Gureisu oppose Kuro.'),('Shizen and the ending','Multiple souls obstruct his meditation. After Oblivion forcibly combines Gyaku and Batsu into Nohar, Rohan produces a pale green Shizen blade but loses their battle. The epilogue connects his fall to Lyra Hartwell’s dreams in Birmingham; Becoming You shows his voice and soul guiding her.'),('Variant distinction','The Rohan designated 2514 in the master reference belongs to Possessed Mind, whose return portal diverges from the main story. Rohan 2531 belongs to the peaceful Miku branch. Their relationships and outcomes should not be automatically applied to the Prime traveller.')],
 [('isekai','Prologue; character sheet pp. 3–5; Chapters 1–14; Epilogue pp. 106–108'),('becoming','Prologue; Chapters 1–4'),('reference','I; V')],['Rohan','Nakamura Rohan','Rohan Prime','Prime Rohan','Original Rohan','Traveler'])
add('grace-gureisu','Gureisu','character',[MAIN],'Yamato-Dimension','Half-Kitsune heir of the deposed royal family',
 'Gureisu is a two-hundred-year-old half-Kitsune, half-human living in Naniwa. She shelters Rohan Nakamura and hides her ancestry from Kuro’s Red Army.',
 {'Age':'200; appears approximately 20','Species':'Half-Kitsune / half-human','Father':'Takane','Grandfather':'Tenno Mori','Appearance':'Black hair, purple eyes, purple kimono, two tails','Shizen class':'Chiryo'},
 [('Fallen royal family','Her grandfather Mori was murdered by his adviser Kuro. Kuro exposed the Kitsune identity of Takane’s wife and ordered the couple’s execution. Gureisu conceals her royal descent and can hide her fox ears and tails through shape-shifting.'),('Shelter and healing','She books Rohan a room at Hoshi, helps him hide from the Red Army and later welcomes him and Ayato into her home. During Yue Ming’s training, her green aura demonstrates a natural healing talent. Grace from Possessed Mind is a separate character, not another name for Gureisu.')],
 [('isekai','Chapters 1, 3, 5–6, 10–13; character sheet pp. 25–26'),('reference','I; V')],['Gureisu of Yamato'])
add('kurayami-ayato','Kurayami Ayato','character',[MAIN],'Ruined-Dimension / 3002','Survivor, combat mentor and father figure',
 'Kurayami Ayato is a rugged survivor of the Ruined-Dimension who rescues Rohan Nakamura and becomes his combat teacher. His sarcasm and habitual smoking conceal the loss of his own family.',
 {'Age':'Unknown; appears in his thirties','Origin':'Ruined-Dimension, year 3002','Family':'Wife and son lost in the portal disaster','Shizen class':'Tatakai','Appearance':'Black hair, stubble, muscular build, tank top'},
 [('The failed experiment','Ayato explains that scientists attempted portal travel and experimented on his son. A catastrophic explosion killed his family and helped destroy organized society. He withdraws into a wooded sanctuary rather than living among the survivors.'),('Mentorship and Yamato','He trains Rohan in strength, stamina and reading opponents, then accompanies him through the return portal to Gureisu. He recruits Einosuke and shows a powerful combat aura in Shizen training. The master reference distinguishes this Prime Ayato from Ayato 2514 in Possessed Mind.')],
 [('isekai','Chapters 6–13; character sheet pp. 51–52'),('reference','I: Wrath of Ayato; V')],['Ayato','Ayato Prime','Prime Ayato','Kurayami'])
add('daichi-issei','Daichi Issei','character',[MAIN],'Yamato-Dimension','Young swordsman resisting the Red Army',
 'Daichi Issei is a twenty-year-old Naniwa swordsman who aids citizens and resists the Red Army after witnessing his parents’ murder as a child.',
 {'Age':'20','Home':'Naniwa','Weapon':'Sword','Eyes':'Yellow','Affiliation':'Rohan’s companions','Shizen class':'Tatakai (lore manual)'},
 [('Meeting Rohan','Rohan finds Issei writing an anti-army message on a wall. After an attempted arrest and a chaotic escape, the two discuss their opposition to the regime. Rohan invites him to join the group at Gureisu’s home.'),('Personality and training','His vigilance can become impulsiveness, but his resistance is rooted in concern for other people rather than loyalty to a ruler. He admires Ayato and joins Yue Ming’s Shizen lessons; the manual lists him among combat-class users.')],
 [('isekai','Chapter 11; character sheet pp. 66–67; Chapter 13; lore manual p. 88')],['Issei','Daichi'])
add('mitsuhiro-einosuke','Mitsuhiro Einosuke','character',[MAIN],'Yamato-Dimension','Reluctant Red Army soldier and prospective rebel spy',
 'Mitsuhiro Einosuke is a twenty-one-year-old Red Army soldier whose conscience conflicts with his compulsory service. Ayato brings him to Rohan’s emerging resistance group.',
 {'Age':'21','Employer':'Red Army','Preferred vocation':'Scholar','Role':'Insider and spy for Rohan’s companions','Appearance':'Red-and-black armour; expressive brown eyes'},
 [('Family pressure','Einosuke wanted to become a scholar, but his father pushed him into military service. He is disturbed by the army’s killing of innocents and imprisonment of children.'),('A bridge inside the army','Rohan proposes using his access to gather intelligence. His character sheet describes a hidden identification charm and a double life assisting the rebellion. The supplied narrative establishes the recruitment, rather than a completed espionage campaign.')],
 [('isekai','Chapters 11–12; character sheet pp. 75–76')],['Einosuke','Mitsuhiro'])
add('yue-ming','Yue Ming','character',[MAIN],'Tang / Yamato-Dimension','Ming Clan refugee and Shizen teacher',
 'Yue Ming is a twenty-four-year-old swordswoman from Tang who flees the persecution of the Ming Clan. Recruited by Gureisu, she teaches Rohan’s companions how to detect and direct Shizen Energy.',
 {'Age':'24','Origin':'Tang','Clan':'Ming Clan','Weapon':'Jian','Classes':'Tatakai; Mamori applications also listed','Appearance':'Black hair with dark-violet tips, violet eyes, Hanfu combat robes'},
 [('The Ming Clan’s secret','Her ancestor fabricated a darkness element through magic and cursed his wife to produce the clan’s unusual hair and eye colours. After the deception was exposed, the Huangdi ordered the clan’s annihilation. Yue escapes but does not know her younger brother’s fate.'),('Teacher and mediator','Yue explains meditation, the body–mind–soul relationship and the danger of spending life energy. She recognises Gureisu’s healing talent and Ayato’s combat potential, and helps Rohan understand why his three souls obstruct synchronization. Yue Mei in Becoming You is a different named character; the excerpts only suggest familiarity, not a confirmed identity.')],
 [('isekai','Chapters 12–13; lore manual pp. 88–90; character sheet pp. 91–92'),('becoming','Chapter 3')],['Yue'])
add('gyaku','Gyaku','character',[MAIN],'Rohan’s inner realm','The independent manifestation of Rohan’s inner critic',
 'Gyaku is the soul-like inner voice whom Rohan Nakamura meets in dreams and meditation. He resembles Rohan but takes a colder, more pessimistic view of their survival.',
 {'Also called':'Gyaku Rohan','Age':'Linked to Rohan; character sheet calls him eternal','Residence':'Inner Realm','Origin':'Unexplained appearance in Rohan’s consciousness','Later fate':'Forcibly fused with Batsu into Nohar'},
 [('Naming and opposition','Initially treated as Rohan’s inner self, he challenges Rohan’s hopes of returning home and saving Gureisu. Yue’s explanation of several souls in one body prompts Rohan to name him Gyaku; he objects to the name.'),('Attempted cooperation','Rohan asks Gyaku to synchronize so that they can use Shizen. Their tentative agreement is interrupted by Batsu and then Oblivion, whose intervention drags both inner figures into a fusion that produces Nohar.')],
 [('isekai','Chapters 4, 9, 13–14; character sheet pp. 93–94')],['Gyaku Rohan'])
add('batsu','Batsu','character',[MAIN,BY,PM],'Nakamura Curse / inner realm','Hostile presence linked to Rohan’s consciousness',
 'Batsu is a malicious, overwhelmingly powerful presence who intrudes on Rohan Nakamura’s consciousness and stopped-time encounters. His hatred of humanity and personal grievance against Rohan are explicit, but the supplied novel leaves his origin unresolved.',
 {'Identity':'Unconfirmed in the main character sheet','Appearance':'Black hoodie and jeans, long blond hair, fire-red eyes','Goal':'Revenge and humanity’s destruction','Connection':'Nakamura bloodline; deal with Oblivion'},
 [('Encounters and the deal','Batsu injures a Red Army commander while time is frozen, threatens Rohan in the Ruined-Dimension and disrupts his Shizen training. During Oblivion’s arrival, he refers to a bargain for power; Oblivion calls him a means to an end.'),('Fusion and reference-only developments','Oblivion forcibly combines Batsu with Gyaku to create Nohar. The master reference calls Batsu a primordial force of hatred and labels the Possessed Mind berserk state as Batsu Takeover. That later label is reference information: the supplied Possessed Mind fight shows red eyes and rage without naming the takeover.')],
 [('isekai','Chapters 2–3, 7–8, 13–14; character sheet pp. 95–96'),('possessed','Chapter 2'),('reference','I: Becoming You; V')],['The Curse','Batsu Takeover'])
add('nohar','Nohar','character',[MAIN,BY],'Inner realm / multiversal conflict','The forced fusion of Gyaku and Batsu',
 'Nohar is the destructive being formed when Oblivion forcibly fuses Gyaku and Batsu inside Rohan’s realm. He defeats Rohan in the climax of The Curse of Isekai.',
 {'Created by':'Oblivion','Components':'Gyaku and Batsu','Weapon':'Jagged blade of dark energy','Victim':'Rohan Nakamura'},
 [('Creation','Oblivion engulfs Batsu in void energy, pulls Gyaku into the same vortex and brings forth a figure displaying features of both. Nohar announces that the two separate identities are gone.'),('The final battle','Nohar overwhelms Rohan’s green Shizen blade and stabs him through the chest. Lyra’s dream and the main story’s epilogue link this defeat to the beginning of Becoming You; the excerpts do not establish Nohar’s later fate.')],
 [('isekai','Chapter 14 pp. 100–105; Epilogue'),('becoming','Prologue')])
add('oblivion','Oblivion','character',[MAIN,BY],'Multiversal','Apex threat seeking the erasure of imperfect realities',
 'Oblivion is the shadow-cloaked multiversal antagonist who regards existence as flawed and seeks a perfect stillness through erasure. The master reference identifies him as the most cursed variant of Rohan.',
 {'Appearance':'Humanoid shrouded in a cloak of void','Objective':'Erase the unstable multiverse','Known acts':'Creates Nohar; destroys Yamato','Reference ranking':'Highest listed threat'},
 [('Intervention','Oblivion enters Rohan’s mind realm through a tear, overpowers Batsu and transforms Batsu and Gyaku into Nohar. He dismisses Batsu’s bargain and leaves after declaring Rohan fallen.'),('Yamato’s destruction','In the epilogue, universes appear as orbiting glass fragments. Oblivion destroys the fragment representing Yamato, erasing that universe and its inhabitants. He also notices Lyra’s emerging role. The reference describes erased infinite timelines, but the supplied novel directly depicts Yamato’s destruction.')],
 [('isekai','Chapter 14; Epilogue pp. 106–108'),('reference','I; V')],['Lord Oblivion'])
add('kuro','Kuro','character',[MAIN],'Yamato-Dimension','Adviser who usurped Tenno Mori’s throne',
 'Kuro is the adviser whom Gureisu identifies as the murderer of Tenno Mori and the impostor ruler of Yamato. His Red Army maintains power through taxation, violence and persecution.',
 {'Title':'Usurping Tenno','Predecessor':'Tenno Mori','Military':'Red Army','Targets':'Takane’s family and non-human residents'},
 [('Seizure of power','Gureisu says Kuro exploited his close relationship with Mori to deceive the royal house. He revealed Takane’s wife as a Kitsune and ordered the couple’s execution.'),('Regime','The Yamato guide describes oppressive taxes, punishment for disrespect and the persecution of Yokai. Rohan plans a resistance against the regime, but the supplied main novel does not narrate a completed overthrow of Kuro.')],
 [('isekai','Chapter 5; Yamato guide pp. 27–28; Chapters 10–12')],['Tenno Kuro'])
add('tenno-mori','Tenno Mori','character',[MAIN],'Yamato-Dimension','Murdered rightful ruler and Gureisu’s grandfather',
 'Tenno Mori is Yamato’s rightful ruler before his adviser Kuro murders him and usurps the throne. He is Takane’s father and Gureisu’s grandfather.',
 {'Status':'Murdered before Rohan’s arrival','Child':'Takane','Grandchild':'Gureisu','Successor':'Kuro, by usurpation'},
 [('Royal family','Gureisu recalls Mori, Takane and Takane’s Kitsune wife as a happy royal family. Kuro’s betrayal destroys this family and drives Gureisu into hiding.')],
 [('isekai','Chapter 5; Gureisu sheet; Yamato guide')],['Mori'])
add('takane','Takane','character',[MAIN],'Yamato-Dimension','Son of Mori and father of Gureisu',
 'Takane is the son of Tenno Mori and the human father of Gureisu. He and his unnamed Kitsune wife are executed on Kuro’s orders after her identity is exposed.',
 {'Father':'Tenno Mori','Spouse':'Unnamed Kitsune woman','Daughter':'Gureisu','Status':'Executed before the main events'},
 [('Persecution','Kuro treats the marriage as infiltration of the royal family by a non-human. Gureisu’s account of their deaths explains both her secrecy and Rohan’s wish to oppose the regime.')],
 [('isekai','Chapter 5 pp. 23–24')])
add('rohan-mother','Rohan’s mother','character',[MAIN],'Home-Dimension / Osaka','Unnamed mother awaiting her missing family',
 'Rohan’s unnamed mother remains in Osaka after both her husband and, later, her son disappear. The family chapter shifts to her perspective to show the cost of the Nakamura disappearances.',
 {'Name':'Not given in the supplied text','Residence':'Nakamura apartment, Osaka','Family':'Rohan Nakamura and his unnamed father'},
 [('The second disappearance','Two months after Rohan vanishes, she recalls the unsuccessful search for her husband and her effort to remain strong for her son. Her father-in-law had told her disturbing stories about a family curse.'),('Unresolved arrival','At the end of Chapter 12.5 a portal opens in the apartment and two figures jump through. The excerpted scene stops before identifying them, so their identities and the outcome of that encounter remain unconfirmed.')],
 [('isekai','Prologue; Chapter 12.5 pp. 77–79')])
add('rohan-father','Rohan’s father','character',[MAIN],'Home-Dimension','Missing father associated with the Nakamura family mystery',
 'Rohan’s unnamed father disappears without explanation before Rohan’s own dimensional displacement. His absence motivates Rohan’s search and his mother’s fear of the Nakamura Curse.',
 {'Name':'Not given','Status':'Missing','Keepsake':'Necklace given to Rohan at age twelve','Family':'Nakamura bloodline'},
 [('Disappearance','His wife recalls a day when he simply failed to return from work. Rohan searched for him, and police inquiries did not locate him. His father had warned the family about a curse; his wife recalls his effort to distance them from troubled relatives.'),('Unanswered questions','The supplied story does not explain where he went. Neither his name nor an identification with another named character is confirmed in these sources.')],
 [('isekai','Prologue; Rohan sheet; Chapter 8; Chapter 12.5')])
# Becoming You: the supplied four chapters establish relationships, not later resolutions.
add('lyra-hartwell','Lyra Hartwell','character',[BY,MAIN],'Birmingham / Becoming You','Eighteen-year-old vessel for Rohan’s surviving soul',
 'Lyra Hartwell is an eighteen-year-old Birmingham student whose dreams of Rohan’s defeat turn into contact with his surviving soul. Her ordinary life becomes a search for the connection between Rohan, Norah and the missing parents.',
 {'Age':'18','Home':'Hartwell family home, Birmingham','Work':'Part-time café job','Best friend':'Yue Mei','Brothers':'James and Henry','Nickname':'Li'},
 [('The dream and investigation','A voice and a reflection of Rohan appear through her bedroom mirror. On @NorahTales she finds a Japanese girl with a matching heirloom, messages her and discovers that Norah also has a painful glowing blue eye and a missing parent.'),('Borrowed movement and meditation','While defending Mei from Meredith Turner, Lyra hears instructions and moves with fighting precision she has never learned. Mei helps her meditate, allowing her to meet Rohan in a water-floored mental void. The supplied excerpt ends early in that conversation.'),('Reference scope','The master reference calls Lyra a neutral-bodied Vessel and names her as the bodily component of the Trinity Key. That mechanism is reference-level information, not an explanation already delivered in the supplied four chapters.')],
 [('isekai','Epilogue'),('becoming','Prologue; Chapters 1–4'),('reference','I; V')],['Lyra','Li'])
add('norah','Norah','character',[BY],'Japan / mirror counterpart','Rohan’s female counterpart and Lyra’s overseas lead',
 'Norah is the Japanese girl behind @NorahTales whom Lyra contacts after recognising a familiar heirloom in a photograph. The reference identifies her as Rohan’s female counterpart.',
 {'Profile':'@NorahTales','Family':'Missing mother; father at home','Interests':'K-pop','Ability':'Painful glowing blue eye','Reference role':'DNA component of the Trinity Key'},
 [('Recognition','Lyra initially finds Norah through social media. Norah’s resemblance to the man in the dream and the silver-and-blue keepsake provide a lead. During their call, Rohan’s voice prompts Lyra to ask about Norah’s absent parents.'),('A planned meeting','Norah says her mother vanished and her father now works excessively and drinks. After confirming the blue eye, she agrees to travel to the UK. The supplied chapters establish the plan, not an arrival or a completed dimensional bridge.')],
 [('becoming','Prologue; Chapters 1–3'),('reference','I: Becoming You')],['@NorahTales','NorahTales'])
add('yue-mei','Yue Mei','character',[BY],'Birmingham','Lyra’s childhood best friend and meditation guide',
 'Yue Mei is Lyra Hartwell’s closest friend since preschool. She takes Lyra’s account seriously, helps her contact Norah and teaches the meditation that leads to the first direct meeting with Rohan’s soul.',
 {'Nickname':'Mei','Friendship':'Lyra Hartwell / Li','Appearance':'Long black hair; grey jumper and blue jeans in Chapter 1','Family connection':'The Hartwells welcome her as family'},
 [('School and support','Mei is targeted by Meredith Turner’s racist bullying. Lyra’s sudden ability to evade and counter an attack alarms both friends, and Mei connects the event to the man from the mirror.'),('Distinct from Yue Ming','Rohan’s voice calls Mei familiar, but the supplied text does not confirm that she is Yue Ming, a reincarnation or a dimensional counterpart. Her surname/given-name arrangement and her modern life are retained as presented rather than merged into the Yamato swordswoman’s entry.')],
 [('becoming','Chapters 1–4')],['Mei'])
add('meredith-turner','Meredith Turner','character',[BY],'Birmingham','School bully confronted by Lyra',
 'Meredith Turner is the school bully who targets Yue Mei with racist abuse and antagonises Lyra for defending her friend.',
 {'Setting':'Lyra and Mei’s school','Role':'School antagonist'},
 [('The first confrontation','When Meredith tries to strike Lyra, Rohan’s guidance enables Lyra to dodge, counter and knock her down. Lyra and Mei flee to the library to discuss the unexplained fighting ability. Meredith subsequently avoids their gaze in class.')],
 [('becoming','Chapter 1; Chapter 2 opening')],['Meredith'])
for slug,title in [('james-hartwell','James Hartwell'),('henry-hartwell','Henry Hartwell')]:
 add(slug,title,'character',[BY],'Birmingham','One of Lyra’s two older brothers',
  f'{title.split()[0]} is one of Lyra Hartwell’s two older brothers. He belongs to the ordinary, noisy family life that contrasts with her new connection to Rohan.',
  {'Family':'Lyra, James and Henry; unnamed Hartwell parents','Home':'Birmingham'},
  [('Family role','The brothers are already at school when Lyra leaves in Chapter 1. At the family meal in Chapter 3, they greet Mei and draw her into a discussion of weekend football. No separate powers or multiversal role are established.')],
  [('becoming','Prologue; Chapters 1 and 3')],[title.split()[0]])
# Possessed Mind: separate the 2514 branch from Prime continuity.
add('rohan-2514','Rohan Nakamura (2514)','character',[PM],'2514','The Rohan whose return portal reaches Grace’s reality',
 'Rohan Nakamura (2514) is the Possessed Mind branch of Rohan identified by the master reference. His attempt to return to Gureisu instead brings him and Ayato into a modern-looking reality where Grace and Candice are fighting Kagura.',
 {'Designation':'2514 (master reference)','Companion':'Kurayami Ayato (2514)','Allies':'Grace and Candice','Abilities shown':'Portal travel, martial arts, green restorative energy'},
 [('The diverging return','Unlike the main story’s successful Yamato reunion, his portal opens onto a modern Japanese setting. He intervenes in Kagura’s fight and helps Candice coordinate attacks. Candice later persuades him to act as bait for an ambush.'),('Rage and recovery','Seeing Grace badly wounded causes a red-eyed burst of violence that drives Kagura to retreat through a dark portal. Grace’s embrace helps calm him, and his green energy restores her depleted stamina. The reference connects a later berserk form to Batsu Takeover and describes a forbidden romance; the supplied chapters only show their first bond.')],
 [('possessed','Chapters 1–3'),('reference','I: Possessed Mind; V')],['Rohan 2514','Rohan-2514','Berserk Rohan'])
add('ayato-2514','Kurayami Ayato (2514)','character',[PM],'2514','Rohan’s travelling mentor in the Possessed Mind branch',
 'Kurayami Ayato (2514) accompanies Rohan through the misdirected portal and helps Grace and Candice oppose Kagura. The master reference ranks this version separately from Prime Ayato.',
 {'Designation':'2514','Companion':'Rohan Nakamura (2514)','Equipment shown':'Cigars; a machine gun borrowed from Candice'},
 [('First battle','Ayato jumps through the portal before its destination is checked. He interrupts Kagura’s attack, trades blows with her and later joins Candice’s ambush preparations.'),('Continuity','His sarcasm, smoking and mentor role resemble the main-story Ayato, but the reference explicitly separates their combat rankings. The excerpt ends after the newcomers reach the sisters’ home, without establishing this variant’s eventual fate.')],
 [('possessed','Chapters 1–3'),('reference','V')],['Ayato 2514','Ayato-2514'])
add('grace','Grace','character',[PM],'2514 / Possessed Mind reality','Cat-eared swordswoman with a timed awakened state',
 'Grace is Candice’s younger sister and a central character of Possessed Mind. She fights Kagura with a katana, rapid regeneration and a limited-duration powered form controlled through her eyepatch.',
 {'Sister':'Candice','Appearance':'Black twin pigtails, crimson eyes, cat ears and glasses','Normal outfit':'Blue sweater and pink skirt','Weapon':'Katana','Powered-state limit':'Ten minutes in the master reference'},
 [('The fight with Kagura','Grace is knocked into a building before Rohan and Ayato join the battle. Kagura accuses her of killing marauders who murdered her family, while Grace insists that her blade serves justice and that she and her sister protect the weak; the earlier events are not directly narrated in this excerpt. Her regeneration repairs severe injuries, but the active form consumes her remaining time and stamina. She gives her eyepatch to Rohan during the ambush, then urgently asks for it back to end the transformation.'),('After the battle','Rohan’s fury at her injuries forces Kagura to retreat. Grace calms him through an embrace; replacing the eyepatch returns her to normal and leaves her exhausted. Rohan restores some stamina before Candice leads everyone home. Grace is then painfully shy around the newcomers.'),('Separate identity','Gureisu is the half-Kitsune royal descendant from Yamato. Grace resembles her enough to confuse Rohan and Ayato initially, but the dialogue explicitly distinguishes them. The master reference’s later Blood Lust and Anti-Terror forms are documented under Grace’s forms rather than treated as events already narrated here.')],
 [('possessed','Chapters 1–3'),('reference','I; V')])
add('candice','Candice','character',[PM],'Possessed Mind reality','Grace’s elder sister and ranged-combat partner',
 'Candice is Grace’s older sister, a weapons user who combines sniper fire, tactical equipment and improvised planning against Kagura.',
 {'Sister':'Grace','Equipment':'Sniper rifle, machine gun, weapon case','Residence':'Shared home with Grace'},
 [('Coordination','Candice immediately joins Rohan’s attack without requiring an introduction. She interrupts Kagura with sniper fire, cuts a blade’s chain and devises an ambush using Rohan as bait. She supplies Ayato with a machine gun.'),('Protective role','She explains Grace’s regeneration and the exhaustion caused by nearing her powered-state limit. After Kagura escapes, she offers the two travellers shelter. The master reference describes her as a necessary tactical counterweight to Grace’s more impulsive awakened form.')],
 [('possessed','Chapters 1–3'),('reference','I; V')])
add('kagura','Kagura','character',[PM],'Demon Realm / Possessed Mind','Demonic adversary wielding chained twin blades',
 'Kagura is the purple-haired, purple-eyed antagonist fought by Grace, Candice, Rohan and Ayato in the supplied Possessed Mind chapters. She wields two chain-linked swords and attacks with a taunting, possessive manner.',
 {'Weapons':'Chained twin swords; combined twinblade configuration','Claimed power source':'Fusion with the Demon Realm’s owner','Escape ability':'Dark portal'},
 [('Claims and attacks','Kagura says that she gained the Demon Realm owner’s power after years trapped there and that she took Grace’s ancestors’ souls. These are her statements in dialogue, not independently narrated confirmations. She can reconfigure her blades and inflicts wounds that test Grace’s regeneration.'),('Retreat and later reference','After Rohan’s furious counterattack and Candice’s sniper shot, Kagura flees through a dark portal. She is not killed in the supplied excerpt. The master reference separately describes a final form able to face Berserk Rohan and True Blood Lust Grace together and to heal by sacrificing minions.')],
 [('possessed','Chapters 1–2'),('reference','V')])
# Miku sub-universe: the novel excerpt ends BEFORE activation of the android.
add('hatsune-miku-3108','Hatsune Miku','character',[MIKU],'Tokyo / 2157','The android at the centre of Project Miku',
 'Hatsune Miku is the living android envisioned by Dr. Akihiro Kendo in Hatsune Miku: Reborn. The supplied chapters document the design of her artificial soul, memories and human-like body rather than a completed awakening.',
 {'Project':'Project Miku','Designers':'Dr. Akihiro Kendo and Hana Sakamoto','Setting':'Tokyo, 2157','Basis':'The earlier virtual singer and her media'},
 [('Artificial soul','Kendo writes an algorithm that gathers and categorises existing Miku media to build a personality. A separate memories directory records experiences and includes basic information about Kendo and Hana. Hana secretly adds further information to her own file, with the implication that it might help communicate her feelings.'),('Body and scope','The proposed body includes synthetic tissue and organs, a realistic voice based on Miku’s soundbanks, a HUD and protective abilities suggested by Hana. The master reference places a confrontation with Teto later in the story. Neither that fight nor the android’s completed activation is present in the two supplied chapters.')],
 [('miku','Chapters 1–2'),('reference','III: Hatsune Miku: Reborn')],['Miku','Project Miku android'])
add('akihiro-kendo','Dr. Akihiro Kendo','character',[MIKU],'Tokyo / 2157','AI engineer who begins Project Miku',
 'Dr. Akihiro Kendo is a thirty-five-year-old Tokyo scientist specialising in AI, software and robot prototypes. Loneliness and his admiration for the forgotten virtual singer Hatsune Miku inspire Project Miku.',
 {'Age':'35','Work':'Tokyo science laboratory','Specialisms':'AI, software development and engineering','Childhood friend':'Hana Sakamoto','Appearance':'Short black hair, glasses and lab coat'},
 [('Private ambition','Although accomplished at engineering, Kendo struggles with relationships. He begins a personal project to construct a living, realistic Miku, working on an artificial soul before considering a synthetic human-like body.'),('Hana and robot rights','Hana assists with the personality algorithm and cares for him during his all-night work. At the bakery he defends a robot cashier from a customer’s abuse, arguing that society already relies on robots for essential services. His incomplete reply is the endpoint of the supplied excerpt.')],
 [('miku','Chapters 1–2')],['Kendo','Akihiro Kendo','Dr. Kendo'])
add('hana-sakamoto','Hana Sakamoto','character',[MIKU],'Tokyo / 2157','Kendo’s childhood friend and Project Miku collaborator',
 'Hana Sakamoto is a twenty-nine-year-old scientist working alongside Kendo. Cheerful, energetic and close to him since childhood, she helps develop the personality system for Project Miku.',
 {'Age':'29','Occupation':'Scientist','Relationship':'Kendo’s childhood friend','Appearance':'Long brown hair, glasses, lab coat; often a ponytail'},
 [('Project collaborator','Hana helps write the algorithm that turns collected media into personality data. She proposes self-defence abilities for Miku so that a future android can resist people with harmful intentions.'),('Unspoken feelings','Hana finds a memories file about herself and adds undisclosed information, hoping Miku might help Kendo understand what she cannot express directly. The text implies affection, but does not quote the inserted content or show a confession. She also tidies his lab and insists that he take time for food and rest.')],
 [('miku','Chapters 1–2')],['Hana','Sakamoto-san','Hana-chan'])
add('kasane-teto','Kasane Teto','character',[MIKU],'Miku sub-universe','Reference-listed opponent in Hatsune Miku: Reborn',
 'Kasane Teto is identified in the master reference as the opponent in a high-stakes battle in Hatsune Miku: Reborn. She does not appear in the two supplied novel chapters.',
 {'Source status':'Reference-only for this role','Project':'Hatsune Miku: Reborn'},
 [('Known role and limits','The project guide establishes a conflict with Teto but supplies no scene, origin, equipment or outcome for that battle. The bakery-owning Teto of the Triple Baka comedy is a separate project version and should not be automatically identified with this opponent.')],
 [('reference','III: Hatsune Miku: Reborn; Untitled Triple Baka project')],['Teto'])
add('miku-triple-baka','Hatsune Miku (Triple Baka)','character',[SPIN],'Triple Baka project','Sixteen-year-old musical prodigy in a comedy continuity',
 'This version of Hatsune Miku is a sixteen-year-old musical prodigy in the untitled Triple Baka slice-of-life project described by the master reference.',
 {'Age':'16','Project':'Untitled Triple Baka slice-of-life project','Co-stars':'Teto and Neru'},
 [('Project-only description','The guide groups her with a thirty-one-year-old bakery owner Teto and Neru’s enemies-to-friends redemption arc. It describes confession-training comedy but provides no chapters, birthplace or connection to Project Miku’s android.')],
 [('reference','III: Untitled Triple Baka Slice-of-Life Project')],['Triple Baka Miku'])
add('teto-triple-baka','Teto (Triple Baka)','character',[SPIN],'Triple Baka project','Thirty-one-year-old bakery owner who loves baguettes',
 'Teto is a thirty-one-year-old bakery owner in the untitled Triple Baka comedy. Her love of baguettes is part of the project’s supplied premise.',
 {'Age':'31','Occupation':'Bakery owner','Project':'Untitled Triple Baka slice-of-life project'},
 [('Continuity','The reference places this Teto alongside a teenage musical prodigy Miku and Neru. It does not give the bakery’s name or establish that this is the Teto involved in Reborn’s conflict.')],
 [('reference','III: Untitled Triple Baka Slice-of-Life Project')],['Bakery Teto'])
add('neru','Neru','character',[SPIN],'Triple Baka project','Character with an enemies-to-friends redemption arc',
 'Neru is a central character in the untitled Triple Baka slice-of-life project. The reference describes a tsundere enemies-to-friends arc leading into confession-training comedy.',
 {'Project':'Untitled Triple Baka slice-of-life project','Narrative role':'Redemption and friendship'},
 [('Available information','Only the project premise is supplied. No age, full name, powers, family history or detailed relationship outcome is established in the files.')],
 [('reference','III: Untitled Triple Baka Slice-of-Life Project')])
add('rohan-2531','Rohan Nakamura (2531)','character',[BELONG],'2531','Retired Rohan of the peaceful Miku branch',
 'Rohan 2531 is the retired version of Rohan in the Miku sub-universe’s peaceful branch. The master reference associates Miku: To Belong to You with a wedding timeline and a gentler, character-focused romance.',
 {'Designation':'2531','Condition':'Retired; rusty Shizen usage','Retained skills':'Martial arts and muscle memory'},
 [('Reference scope','The power index places him in the human-baseline tier because his Shizen practice is rusty. The supplied files include no chapters of Miku: To Belong to You and do not establish an exact marriage duration or a detailed wedding chronology.')],
 [('reference','III: Miku: To Belong to You; V')],['Rohan 2531','Rohan-2531'])
for slug,title,role in [('spider-man-92210','Spider-Man (Earth-92210)','the time-travelling hero who teams up with Captain America'),('captain-america-92210','Captain America (Earth-92210)','Spider-Man’s ally against Hydra and Red Skull'),('red-skull-92210','Red Skull (Earth-92210)','an antagonist opposed by Spider-Man and Captain America')]:
 add(slug,title,'character',[SPIN],'Earth-92210','Character in the reference-listed time-travel project',
  f'{title} is {role} in the untitled Spider-Man project described in the WCU master reference.',
  {'Continuity':'Earth-92210','Source status':'Project premise only'},
  [('Limits of the source','The guide says the heroes battle Hydra and Red Skull across history. It provides no civilian identity, detailed biography, combat scenes or outcome for this specific version.')],
  [('reference','IV: Untitled Spider-Man Story (Earth 92210)')])
# Locations: do not infer real-world districts or invent an unprovided city name.
def loc(slug,title,stories,code,subtitle,summary,sections,refs,info=None,aliases=()):
 add(slug,title,'location',stories,code,subtitle,summary,info or {'Continuity':code},sections,refs,aliases)
loc('home-dimension','Home-Dimension',[MAIN],'Home-Dimension / 2019','Rohan’s modern origin world',
 'The Home-Dimension is Rohan Nakamura’s origin reality, set in 2019. Osaka and Kobe anchor his domestic and working life before the curse displaces him.',
 [('Modern routine','Dimensional travel is regarded as theoretical rather than an accessible power. The guide contrasts modern urban life with Yamato’s feudal setting and the Ruined-Dimension’s future.'),('Time and absence','Time continues while Rohan trains in other worlds. Chapter 12.5 shows his mother still awaiting him two months after his disappearance, with the earlier loss of his father unresolved.')],
 [('isekai','Prologue; Home-Dimension guide pp. 4–5; Chapter 12.5')],{'Period':'2019','Primary cities':'Osaka and Kobe'})
loc('osaka','Osaka',[MAIN],'Home-Dimension / 2019','Rohan’s home city',
 'Osaka is the Japanese city where Rohan lives with his mother in the Home-Dimension. Their apartment is the point of departure for his displacement.',
 [('Family setting','Local rumours about his missing father contribute to Rohan’s difficult home life. His modern bomber jacket and jeans become a recognizable personal look; the narrative later contrasts them with Yamato clothing.')],
 [('isekai','Prologue; Home-Dimension guide; Chapter 13')])
loc('kobe','Kobe',[MAIN],'Home-Dimension / 2019','Location of the hospital where Rohan works',
 'Kobe is the city containing the hospital where Rohan is a trained medical assistant before dimensional travel interrupts his life.',
 [('Work and identity','The hospital work establishes his preference for helping and healing people. No hospital name or department is given in the supplied text.')],
 [('isekai','Prologue; Home-Dimension guide')])
loc('nakamura-apartment','Nakamura apartment',[MAIN],'Osaka / Home-Dimension','Family home and portal encounter site',
 'The Nakamura apartment is the Osaka home shared by Rohan and his mother. His movement through a doorway marks the beginning of his displacement into Gureisu’s house.',
 [('Home and disappearance','The Home-Dimension guide treats the apartment as the focus of the family’s disappearances. His mother’s later recollection specifies that his father failed to return from work; the precise site and mechanism of the father’s disappearance remain unresolved.'),('The later portal','Two months after Rohan vanishes, a spinning portal opens in the living room and two figures arrive. Chapter 12.5 ends before they are named.')],
 [('isekai','Prologue; Home-Dimension guide; Chapter 12.5')])
loc('yamato-dimension','Yamato-Dimension',[MAIN],'Yamato-Dimension','Feudal-style world of humans, Yokai and the Red Army',
 'The Yamato-Dimension is the traditional Japanese-style reality in which Rohan meets Gureisu. Its beautiful towns exist under Kuro’s oppressive rule.',
 [('Land and government','Naniwa, the royal palace, Restaurant Azuma and Hoshi guesthouse are established locations. Kuro’s Red Army enforces taxes and hunts non-humans after the royal family’s overthrow.'),('Ending','The epilogue explicitly shows Oblivion destroying the Yamato Universe and everyone then within it. This outcome belongs to the main novel; Possessed Mind branches away before the return to Yamato.')],
 [('isekai','Chapters 1–6; Yamato guide pp. 27–28; Epilogue')],{'Period':'Feudal Japanese style','Ruler':'Kuro, usurping Tenno','End state':'Destroyed by Oblivion'},['Yamato','Yamato Universe'])
loc('naniwa','Naniwa',[MAIN],'Yamato-Dimension','Town where Rohan first meets Gureisu',
 'Naniwa is the Yamato town containing Gureisu’s home, markets, guesthouses and the streets patrolled by the Red Army.',
 [('Encounters','Rohan first sees wooden traditional houses after fleeing Gureisu’s room. He confronts soldiers, hides in Restaurant Azuma and later meets Issei while looking for allies in the alleys.'),('Local distinction','Although Rohan is surprised that Gureisu has never heard of Osaka, the guide presents Naniwa as part of another dimension. No equation with modern Osaka’s real geography is required to understand this setting.')],
 [('isekai','Prologue; Chapters 1–6, 11–12; Yamato guide')])
loc('yamato-royal-palace','Yamato royal palace',[MAIN],'Yamato-Dimension','Seat of power occupied by Kuro',
 'The royal palace is the seat of Yamato’s government, occupied by Kuro after his usurpation of Tenno Mori.',
 [('Political role','It anchors the fallen royal lineage of Gureisu, Takane and Mori. The supplied novel establishes the palace through the dimension guide but does not narrate a completed palace assault.')],
 [('isekai','Yamato guide pp. 27–28; Chapter 5')])
loc('restaurant-azuma','Restaurant Azuma',[MAIN],'Naniwa / Yamato','Udon restaurant and temporary refuge',
 'Restaurant Azuma is the Naniwa restaurant where Gureisu brings Rohan after the stopped-time encounter with the Red Army.',
 [('Food and danger','The smell of udon draws Rohan’s attention. On a later visit, diners mistake his unusual clothes for a connection to the regime. Gureisu hides him in the kitchen as soldiers approach, and his fear precedes his displacement to the Ruined-Dimension.')],
 [('isekai','Chapters 3 and 6; Yamato guide')],aliases=['Azuma’s','Azuma'])
loc('hoshi-guesthouse','Hoshi guesthouse',[MAIN],'Naniwa / Yamato','Rohan’s first rented room in Yamato',
 'Hoshi is the guesthouse where Gureisu rents Rohan a room after his first confrontation with the Red Army.',
 [('Early refuge','The room contains a futon and kotatsu. Gureisu visits to check on him, and their conversation begins a deeper friendship. He later stays in her home rather than continuing to use the guest room.')],
 [('isekai','Chapters 3–5; Chapter 13')],aliases=['Hoshi'])
loc('ruined-dimension','Ruined-Dimension',[MAIN,PM],'Ruined-Dimension / 3002','Future wasteland scarred by failed portal experiments',
 'The Ruined-Dimension is Ayato’s post-apocalyptic home in the year 3002. Destroyed cities, bandits and scattered technological remains surround pockets of survivors.',
 [('Collapse and survival','Ayato blames a failed portal experiment for the catastrophe that killed his family. The guide names the Great Collapse and a subsequent age of lawlessness.'),('Training and branches','Rohan spends two weeks training at Ayato’s wooded shelter. Their attempted departure reaches Yamato in the main narrative but a modern variant reality in Possessed Mind. The guide’s account of the collapse as centuries old and Ayato’s direct family recollection are both retained as an unresolved chronology issue.')],
 [('isekai','Chapters 6–10; Ruined-Dimension guide pp. 49–50'),('possessed','Chapter 1')],{'Year':'3002','Threats':'Bandits and social collapse'})
loc('ruined-city','Ruined city',[MAIN],'Ruined-Dimension / 3002','Shattered urban landscape visible from Ayato’s shelter',
 'The ruined city consists of destroyed high-rise buildings that Rohan can see from the woods around Ayato’s shelter.',
 [('Practical role','Ayato uses the skyline to illustrate the consequences of humanity’s portal experiments. He and Rohan enter the ruins to scavenge food and supplies during training.')],
 [('isekai','Chapters 7–8; Ruined-Dimension guide')])
loc('ayato-sanctuary','Ayato’s sanctuary',[MAIN,PM],'Ruined-Dimension / 3002','Isolated woodland shelter and training ground',
 'Ayato’s sanctuary is the hut in the woods where he shelters Rohan after finding him unconscious. The dimension guide identifies it as a rare place of safety.',
 [('Mentorship','Rohan recovers here, learns about the blue eye and trains in combat nearby. The hut’s surroundings include trees used for practice and a view of the ruined city.'),('Departure','The return portal is opened while Ayato packs their belongings. The main story and Possessed Mind use this departure as their branching point.')],
 [('isekai','Chapters 6–10; Ruined-Dimension guide'),('possessed','Chapter 1')])
loc('dead-zones','Dead Zones',[MAIN],'Ruined-Dimension','Wasteland between surviving settlements',
 'The Dead Zones are stretches of ruined land between settlements in the Ruined-Dimension guide.',
 [('Landscape','The guide describes heavy-feeling air and rusted technological remains. It does not establish a named settlement, expedition or battle within a particular Dead Zone.')],
 [('isekai','Ruined-Dimension guide p. 49')])
loc('tang','Tang',[MAIN],'Yamato-era world','Yue Ming’s homeland and the elemental clans’ country',
 'Tang is the country Yue Ming identifies as her home, which Rohan understands as the counterpart of China in this time period.',
 [('Political landscape','The Huangdi rules alongside prominent clans associated with water, fire, wind and earth. The Ming Clan’s invented darkness tradition becomes the cause of its persecution.'),('Refugee connection','Yue travels to Yamato after fleeing the destruction of her clan. The supplied text does not assign Tang a separate numerical universe code.')],
 [('isekai','Chapter 12; Yue Ming sheet pp. 91–92')])
loc('inner-realm','Inner Realm',[MAIN,BY],'Mental / spiritual space','Water-floored realm reached through dreams and meditation',
 'The Inner Realm is the dark, apparently boundless mental space where Rohan encounters Gyaku and Batsu. Becoming You presents a related void within Lyra’s mind where she meets Rohan’s soul.',
 [('Access and inhabitants','The floor looks like water but can support standing. Rohan first enters through sleep and later intentionally through meditation. Lyra reaches her own mental void with Mei’s meditation guidance.'),('Different uses of “void”','The stopped-time realm Batsu introduces during the street attack, the mind realm and Oblivion’s destructive void imagery are connected motifs, but the sources do not formally identify every use of the word as one geographical place.')],
 [('isekai','Chapters 3–4, 9, 13–14; Gyaku sheet'),('becoming','Chapters 3–4')],aliases=['Void in your Mind','mind realm'])
loc('birmingham','Birmingham',[BY,MAIN],'Becoming You reality','Lyra Hartwell’s modern home city',
 'Birmingham is the British setting of Becoming You and of The Curse of Isekai’s epilogue. Lyra’s school, family home, local café and park provide ordinary surroundings for the emerging soul connection.',
 [('Investigation','Lyra and Mei discuss Rohan’s voice and communicate with Norah from their neighbourhood. No street address or named school is supplied; Norah’s proposed trip to the UK has not yet occurred when the excerpt ends.')],
 [('isekai','Epilogue'),('becoming','Prologue; Chapters 1–4')])
loc('hartwell-home','Hartwell family home',[BY],'Birmingham','Domestic centre of Lyra and Mei’s friendship',
 'The Hartwell family live in a semi-detached Birmingham house. Lyra shares it with her parents and older brothers James and Henry.',
 [('Bedroom and family','Rohan first appears in Lyra’s bedroom mirror, and she later reaches the mental void while meditating there with Mei. Downstairs, the family welcomes Mei as one of their own during a fish-and-chips meal.')],
 [('becoming','Prologue; Chapters 3–4')])
loc('lyra-school','Lyra’s school',[BY],'Birmingham','Unnamed school attended by Lyra and Mei',
 'Lyra’s school is the unnamed Birmingham school where Meredith Turner bullies Mei and provokes Lyra’s first demonstration of borrowed fighting skill.',
 [('The library refuge','After the confrontation, Lyra and Mei hide in the school library and connect the unexplained movements to Rohan. The text does not provide a school name or specific real-world campus.')],
 [('becoming','Chapters 1–2')])
loc('birmingham-local-cafe','Lyra and Mei’s local café',[BY],'Birmingham','The friends’ regular meeting place near school',
 'The unnamed café near Lyra’s school is the regular meeting spot for Lyra and Mei. They discuss the dream and later speak with Norah there by phone.',
 [('Conversations','Coffee, tea and snacks accompany their investigation. This location is not given a trading name, so it remains separate from named restaurants in Yamato and Tokyo.')],
 [('becoming','Chapters 1–3')])
loc('birmingham-park','Lyra and Mei’s park',[BY],'Birmingham','Neighbourhood park where Rohan asks Lyra to meditate',
 'Lyra and Mei walk through their favourite local park after arranging Norah’s proposed visit. Here Rohan’s voice tells Lyra to learn meditation.',
 [('The next step','Mei offers to teach Lyra at home. No official park name or connection to a real Birmingham landmark is established.')],
 [('becoming','Chapter 3')])
loc('possessed-mind-reality','Possessed Mind reality',[PM],'2514 branch','Modern-looking Japanese world reached by the wrong portal',
 'The Possessed Mind reality is the destination Rohan and Ayato reach while trying to return to Gureisu. Its modern Japanese appearance immediately distinguishes it from Yamato’s ancient setting.',
 [('Arrival','An explosion draws the travellers toward a city where Grace and Kagura are fighting. Candice joins them, and the battle ends with Kagura retreating through a dark portal.'),('Geographic limits','The source provides no city name or exact calendar year for this destination. The master reference identifies the travellers as 2514 variants; that designation is not evidence that the city itself is named 2514.')],
 [('possessed','Chapters 1–3'),('reference','I; V')])
loc('demon-realm','Demon Realm',[PM],'Possessed Mind','Realm described in Kagura’s account of her power',
 'The Demon Realm is mentioned by Kagura during the Possessed Mind battle. She claims that years there ended with her fusing with its owner and taking his powers.',
 [('Source limits','Kagura also speaks of taking Grace’s ancestors’ souls. The provided chapters show neither a journey into the Demon Realm nor an independently narrated account of its ruler. Her claims are therefore attributed to her rather than treated as a complete history.')],
 [('possessed','Chapter 2')])
loc('grace-candice-home','Grace and Candice’s home',[PM],'Possessed Mind reality','Shelter offered to the two dimensional travellers',
 'Grace and Candice bring Rohan and Ayato to their home after Kagura’s retreat. The supplied third chapter begins in its living room.',
 [('Hospitality','Candice changes out of tactical clothes and returns to sit with the guests. Grace, now in her normal outfit, hides behind the couch because of her shyness and attraction to Rohan. The supplied chapter ends before further domestic events unfold.')],
 [('possessed','Chapters 2–3')])
loc('tokyo-2157','Tokyo (2157)',[MIKU],'Miku sub-universe / 2157','High-technology city surrounding Project Miku',
 'Tokyo in 2157 is the setting of Hatsune Miku: Reborn. Kendo and Hana work in a laboratory amid advanced robotics, anti-gravity vehicles and pervasive advertising.',
 [('Technology and daily life','Robot police work under human oversight, people receive robotic body parts, and commercial AI assistants have legal rights. Traditional businesses still exist alongside mass-produced artificial food. The narrator recalls a rejected 2093 proposal for implanted microchips and describes artificial calorie-burning pills as part of this fictional society.'),('Separate timeline','This technologically advanced city is not the ruined year-3002 world where Ayato lives. The supplied files do not establish a shared catastrophe or history between those two settings.')],
 [('miku','Chapter 1')])
loc('kendo-laboratory','Kendo’s laboratory',[MIKU],'Tokyo / 2157','Workplace where Project Miku’s code takes shape',
 'Kendo’s laboratory is part of a Tokyo science workplace where Kendo and Hana develop robot prototypes and the early software for Project Miku.',
 [('The overnight work','Kendo’s all-night coding leaves discarded notes and a depleted laptop. Hana tidies the space, studies the personality algorithm and edits her memories file. No institutional laboratory name is supplied.')],
 [('miku','Chapters 1–2')])
loc('kendo-apartment','Kendo’s apartment',[MIKU],'Tokyo / 2157','Home where the idea for Project Miku begins',
 'Kendo’s apartment is the untidy home where he listens to old Hatsune Miku songs and conceives his android project.',
 [('Private life','The room contains a television, laptop, futon and scattered noodle cups. Its ordinary appearance contrasts with Tokyo’s technological advances and underscores that better machines have not solved Kendo’s loneliness.')],
 [('miku','Chapter 1')])
loc('uncle-yamanaka-ramen','Uncle Yamanaka’s Traditional Ramen',[MIKU],'Tokyo / 2157','Traditional ramen shop favoured by Kendo and Hana',
 'Uncle Yamanaka’s Traditional Ramen is the Tokyo restaurant where Kendo finally explains Project Miku’s purpose to Hana.',
 [('Design conversation','Its wooden tables and counter seats recall older restaurant styles. Over ramen, the scientists list features for Miku’s voice, human-like body, artificial soul and defensive powers.')],
 [('miku','Chapter 1 pp. 6–9')])
loc('bakery-opposite-lab','Bakery opposite the laboratory',[MIKU],'Tokyo / 2157','Unnamed bakery with a robot cashier',
 'The bakery opposite Kendo’s laboratory serves French pastries and Italian coffee. Kendo and Hana visit after his overnight work.',
 [('Robot-rights confrontation','A customer abuses the robot cashier, and Kendo challenges him. The excerpt ends during the argument. Nothing in the source names this bakery or associates it with the separate Triple Baka bakery owned by Teto.')],
 [('miku','Chapter 2 pp. 12–14')])
loc('earth-92210','Earth-92210',[SPIN],'Earth-92210','Reference-listed setting for the Spider-Man time-travel story',
 'Earth-92210 is the designated Earth of the untitled project in which Spider-Man and Captain America fight Hydra and Red Skull across history.',
 [('Available setting information','Only the project premise is supplied. Specific eras, locations, identities and outcomes of the time-travel conflict are not described.')],
 [('reference','IV: Untitled Spider-Man Story (Earth 92210)')],aliases=['Earth 92210'])
# Story and project articles include only events available in these files.
add('the-curse-of-isekai','The Curse of Isekai','lore',[MAIN],'Prime storyline','The central dimensional-travel saga',
 'The Curse of Isekai follows Rohan Nakamura from modern Osaka into Yamato and the Ruined-Dimension. Its supplied third edition combines an external rebellion with the conflict among Rohan, Gyaku and Batsu.',
 {'Author':'Weebokage / Rewand Hassan Salih','Edition supplied':'Third edition, revised 2026','Original release':'2023 (author’s afterword)','ISBN':'9798852036773'},
 [('Story trajectory','After meeting Gureisu, Rohan trains with Ayato and returns to Yamato to gather companions against Kuro’s Red Army. Yue Ming’s Shizen instruction exposes the difficulty of three souls sharing one body.'),('Ending and sequel','Oblivion creates Nohar, who defeats Rohan in the inner realm. The epilogue destroys Yamato and introduces Lyra Hartwell in Birmingham, setting up Becoming You. Possessed Mind uses an alternate departure from Ayato’s shelter rather than continuing this exact ending.')],
 [('isekai','Complete supplied third edition; afterword pp. 109–110'),('reference','I')],['The Curse of Isekai novel'])
add('becoming-you','Becoming You: A Curse of Isekai Story','lore',[BY],'Birmingham / sequel continuity','Lyra’s investigation of Rohan’s surviving soul',
 'Becoming You shifts the perspective to Lyra Hartwell, whose connection to Rohan’s soul turns a Birmingham schoolgirl’s life into a dimensional mystery.',
 {'Viewpoint':'Lyra Hartwell','Manuscript supplied':'Prologue and Chapters 1–4','Reference mechanism':'Trinity Key'},
 [('Supplied narrative','Lyra dreams Rohan’s fatal battle, contacts Norah online, borrows Rohan’s combat responses while protecting Mei and learns meditation. Chapter 4 ends early in Lyra’s first direct conversation with Rohan.'),('Reference outline','The guide describes Lyra as the Vessel and combines Norah’s DNA, Rohan’s soul and Lyra’s body into the Trinity Key. It also names Batsu’s origin and the missing parents as investigative mysteries. These are outline details, not resolutions revealed in the supplied chapters.')],
 [('becoming','Complete supplied excerpt'),('reference','I: Becoming You')],['Becoming You'])
add('possessed-mind','Possessed Mind: A Curse of Isekai Story','lore',[PM],'2514 branch','Alternate return portal, demonic conflict and emerging romance',
 'Possessed Mind is the alternate branch in which Rohan and Ayato fail to return to Gureisu and instead encounter Grace, Candice and Kagura in a different reality.',
 {'Manuscript supplied':'Chapters 1–3; Chapter 3 is incomplete','Lead cast':'Rohan 2514, Ayato 2514, Grace, Candice and Kagura','Image type':'Book cover'},
 [('The supplied battle','A misdirected portal leads into Grace and Kagura’s fight. The travellers and sisters cooperate in an ambush; Rohan’s rage forces Kagura to escape. Grace’s timed form leaves her exhausted, and the survivors seek shelter at the sisters’ home.'),('Later outline and cover','The master reference outlines a forbidden romance complicated by a demonic curse and later transformed states. Those developments are not fully narrated in this excerpt. The image attached to this story is the original supplied file named The Curse of Isekai Possessed Mind.jpg; its composite cover artwork is kept intact rather than repurposed as a character portrait.')],
 [('possessed','Complete supplied excerpt'),('reference','I: Possessed Mind; V'),('cover','Original supplied JPEG')],['Possessed Mind'],image='https://wcu.weebokage.com/assets/wiki/lore/possessed-mind.jpg')
add('hatsune-miku-reborn','Hatsune Miku: Reborn','lore',[MIKU],'Tokyo / 2157','Sci-fi story about creating a living Hatsune Miku',
 'Hatsune Miku: Reborn centres on Kendo’s attempt to create a living Miku in a society of advanced AI and robots. The available text explores loneliness, friendship, artificial personhood and the beginnings of Project Miku.',
 {'Manuscript supplied':'Chapters 1–2','Setting':'Tokyo, 2157','Core scientists':'Dr. Akihiro Kendo and Hana Sakamoto'},
 [('Early development','Kendo starts an artificial personality and memory architecture; Hana helps him plan a human-like body and protective abilities. Their relationship and Tokyo’s treatment of robots frame the project.'),('Excerpt boundary','The supplied text stops in the bakery confrontation with a hostile customer. The guide mentions a later battle against Teto, but no such scene, completed activation or final outcome is supplied.')],
 [('miku','Complete supplied excerpt'),('reference','III')])
for slug,title,stories,summary,detail,locator in [
 ('miku-to-belong-to-you','Miku: To Belong to You',[BELONG],'A peaceful romance project centred on Rohan Nakamura and a wedding timeline.','The guide presents a softer, character-driven story separate from Reborn’s high-intensity conflict. Its power index identifies a retired Rohan 2531. No chapters, marriage duration or detailed wedding sequence are supplied.','III; V'),
 ('wrath-of-ayato','Wrath of Ayato',[SPIN],'A canon prequel devoted to Ayato’s backstory.','The guide says the project develops the history, combat styles and personal conflicts behind Ayato’s later bond with Rohan. No prequel chapters are present, so the main novel’s account of his lost family remains the directly available narrative.','I'),
 ('grace-candice-prequel','Untitled Possessed Mind prequel',[PM,SPIN],'An untitled prequel about Grace and Candice before Possessed Mind.','The project guide establishes its subject but gives no scene-by-scene events, title, release status or chronology beyond its prequel role.','I'),
 ('ddlc-rohanmc','DDLC: RohanMC',[SPIN],'A psychological crossover combining Doki Doki Literature Club with WCU multiversal mechanics.','The reference describes reality, code and human consciousness as its concerns. It supplies no individual scenes or confirmation of a specific crossover character’s appearance.','II'),
 ('triple-baka-project','Untitled Triple Baka slice-of-life project',[SPIN],'A comedy premise featuring a teenage musical prodigy Miku, a bakery-owning Teto and Neru.','The supplied outline establishes Miku as sixteen, Teto as thirty-one and Neru’s enemies-to-friends redemption arc. It culminates in confession-training comedy, without supplying chapters or a final title.','III'),
 ('spider-man-92210-story','Untitled Spider-Man story (Earth-92210)',[SPIN],'A time-travel project pairing Spider-Man with Captain America against Hydra and Red Skull.','The reference places the battle across history on Earth-92210. It does not specify which historical eras, how the time travel works or how the conflict ends.','IV'),
 ('sailor-black','Sailor Black',[SPIN],'A darker, magical-girl-inspired WCU project.','Only the project’s tonal and genre description is supplied. The reference does not establish a civilian identity, cast, setting or plot sequence.','IV'),
 ('protagonist-search-story','The Protagonist-Search Story',[SPIN],'A meta-narrative about characters searching for their narrative purpose.','The supplied master reference gives the project premise only. No protagonist names, locations or ending are provided.','IV'),
 ('glitch-story','The Glitch Story',[SPIN],'An experimental reality-breaking project focused on dimensional anomalies.','The guide describes a technical, glitch-oriented arc but supplies no named cast, specific event or resolution.','IV'),
]:
 add(slug,title,'lore',stories,'Reference-listed project','Project described in the WCU master guide',summary,{'Source status':'Reference outline only'},[('Available premise',detail)],[('reference',locator)])
add('red-army','Red Army','lore',[MAIN],'Yamato-Dimension','Kuro’s military and enforcement apparatus',
 'The Red Army is the red-and-black-armoured force serving Yamato’s current Tenno. It collects oppressive taxes, punishes opposition and supports Kuro’s persecution of non-humans.',
 {'Ruler served':'Kuro','Uniform':'Red-and-black samurai-style armour','Known member':'Mitsuhiro Einosuke'},
 [('Occupation','Rohan first confronts soldiers threatening a woman who cannot pay. The incident brings him into conflict with the regime, and later soldiers search Restaurant Azuma for him.'),('Resistance and internal dissent','The army killed Issei’s parents, while Einosuke’s forced service illustrates that not every member supports its cruelty. The Shizen manual lists its elites among Tatakai users.')],
 [('isekai','Chapters 2, 5–6, 11–12; Yamato guide; Shizen manual')],['The Red Army'])
add('yamato-rebellion','Rohan’s Yamato resistance','lore',[MAIN],'Yamato-Dimension','The companions recruited against the Red Army',
 'Rohan’s Yamato resistance begins as a plan to assemble trusted companions against Kuro and the Red Army, rather than a fully formed national army.',
 {'Core companions':'Rohan, Gureisu, Ayato, Issei, Einosuke and Yue Ming','Meeting place':'Gureisu’s home'},
 [('Recruitment','Rohan asks Gureisu and Ayato to find allies, then recruits Issei himself. Ayato brings Einosuke, and Gureisu brings Yue Ming. Their shared losses form the basis of their emerging cooperation.'),('Limits','The novel depicts recruitment and Shizen training, not a successful overthrow of Kuro. This group should not be automatically equated with the separate “Rohan Resistance” named in older unsourced archive entries.')],
 [('isekai','Chapters 10–13')])
add('ming-clan','Ming Clan','lore',[MAIN],'Tang','Persecuted lineage founded on a fabricated darkness element',
 'The Ming Clan is Yue Ming’s family clan in Tang. Its founder sought status among elemental clans by artificially creating the appearance of a darkness tradition.',
 {'Known member':'Yue Ming','Founder':'Unnamed ancestor of Yue','Claimed element':'Darkness; fabricated through magic'},
 [('The deception','Yue says her ancestor used magic and cursed his wife to create distinctive hair and eyes. This persuaded others that the clan possessed a unique element, despite having no genuine elemental foundation.'),('Persecution','Once exposed, the deception led the Huangdi to order annihilation of the clan. Some members fled, some were arrested and others were killed. Yue’s younger brother’s fate remains unknown.')],
 [('isekai','Chapter 12 pp. 71–73')])
add('tang-elemental-clans','Elemental clans of Tang','lore',[MAIN],'Tang','Water, fire, wind and earth lineages',
 'Tang’s principal elemental clans specialise in different expressions of Shizen Energy. Yue names Shui, Huo, Feng and Tu while explaining her own clan’s persecution.',
 {'Shui':'Water','Huo':'Fire','Feng':'Wind','Tu':'Earth','Ruler':'The Huangdi, alongside the clans'},
 [('Clan and element','An elemental specialism supports each clan’s standing. The Ming Clan originally lacked such an element, motivating its founder to manufacture an apparent darkness tradition.'),('Scope','The sources name the four clans and elements but provide no individual leaders, strongholds or complete techniques for each.')],
 [('isekai','Chapter 12 pp. 71–73')],['Shui Clan','Huo Clan','Feng Clan','Tu Clan'])
add('nakamura-curse','Nakamura Curse','lore',[MAIN,BY,PM],'Nakamura family / multiversal','Unresolved inheritance of disappearance and suffering',
 'The Nakamura Curse is the family affliction associated with unexplained disappearances and traumatic losses. The Home-Dimension guide connects it to Rohan and his father.',
 {'Affected family':'Nakamura bloodline','Known mystery':'Missing father; later displacement of Rohan','Origin':'Not resolved in the supplied narrative'},
 [('Family testimony','Rohan’s mother recalls his paternal grandfather’s warnings and troubling events involving his father’s brother and that brother’s family. The reference places the curse among the central saga’s mysteries.'),('Batsu and counterparts','Batsu is linked to the bloodline, while Becoming You introduces Norah’s missing mother and similar blue eye. The supplied files do not establish a complete genealogy, identify the absent parents’ destinations or explain the curse’s origin.')],
 [('isekai','Home-Dimension guide; Chapter 12.5; Batsu sheet'),('becoming','Chapters 2–3'),('reference','I')])
add('great-collapse','Great Collapse','lore',[MAIN],'Ruined-Dimension','Portal-experiment disaster behind the ruined world',
 'The Great Collapse is the catastrophic failure described by the Ruined-Dimension guide as the event that shattered the world’s infrastructure and organised society.',
 {'Cause described':'Failed dimensional portal experiment','Aftermath':'Lawlessness, bandits and fragmented settlements'},
 [('Ayato’s account','Ayato says researchers experimented on his son while attempting dimensional travel. Their portal exploded, his family died and survivors were left among ruins.'),('Chronology caution','The dimension guide calls the catastrophe centuries old, while Ayato recounts his own direct family involvement. The sources do not reconcile those statements; no invented date or explanation is supplied here.')],
 [('isekai','Chapter 7; Ruined-Dimension guide pp. 49–50')])
add('yamato-erasure','Destruction of Yamato','lore',[MAIN,BY],'Yamato Universe','Oblivion’s erasure at the end of the main novel',
 'The destruction of Yamato is the explicit multiversal erasure shown in The Curse of Isekai’s epilogue, after Nohar defeats Rohan.',
 {'Agent':'Oblivion','Location':'Yamato Universe','Timing':'Main-novel epilogue'},
 [('Glass universes','Oblivion stands among glass fragments reflecting individual universes. He shatters the Yamato fragment, and the narration states that the universe and everyone in it are destroyed.'),('Continuity','Lyra’s awakening in Birmingham follows Rohan’s fall and leads into Becoming You. The alternate Possessed Mind portal sequence occurs along a different branch; its characters’ fates are not overwritten by this main-story ending.')],
 [('isekai','Chapter 14; Epilogue pp. 106–108'),('reference','I')])
add('project-miku','Project Miku','lore',[MIKU],'Tokyo / 2157','Artificial soul and human-like android research',
 'Project Miku is Kendo and Hana’s effort to turn Hatsune Miku from a remembered virtual singer into a living, self-aware android.',
 {'Initiator':'Dr. Akihiro Kendo','Collaborator':'Hana Sakamoto','Main components':'Artificial soul, memory system and synthetic body'},
 [('Soul and memory','A media-collecting algorithm categorises material about Miku into personality files. A separate memories system records experiences and includes identity data about Kendo and Hana.'),('Body and defence','The scientists plan a human-like voice, singing ability, HUD and synthetic bodily structures. Hana proposes protective abilities, while Kendo is still considering how synthetic organs and an android architecture might work together. The excerpt stops before completion.')],
 [('miku','Chapters 1–2')])
add('ai-rights-2157','AI rights in 2157','lore',[MIKU],'Tokyo / 2157','Personhood and prejudice in Reborn’s robot society',
 'Hatsune Miku: Reborn depicts commercial robots whose advanced AI has personality, thought and legal rights. Regulations govern their creation, use and treatment.',
 {'Context':'Domestic robots, robot police and medical support','Conflict':'Prejudice against artificial beings'},
 [('Rights and dependence','Although robots can be purchased, the story states that legal protections apply. Kendo points to society’s reliance on medical and service robots when confronting a customer who abuses a cashier.'),('Narrative boundaries','The novel gives a social premise and an argument, not the text of a statute or a complete theory of AI personhood. No real-world legal claim is implied.')],
 [('miku','Chapter 1 pp. 1–2; Chapter 2 pp. 12–14')])
add('hydra-92210','Hydra (Earth-92210)','lore',[SPIN],'Earth-92210','Reference-listed enemy organisation',
 'Hydra is the organisation opposed by Spider-Man and Captain America in the Earth-92210 time-travel project.',
 {'Associated antagonist':'Red Skull (Earth-92210)','Source status':'Project outline only'},
 [('Reference scope','The master guide names Hydra in the premise but supplies no local leadership structure, membership list, historical operations or ending.')],
 [('reference','IV')])
add('wcu-power-scaling','WCU power-scaling index','lore',[MAIN,PM,MIKU,BELONG],'Cross-project reference','The master guide’s ordered combat tiers',
 'The WCU master reference provides an ordered power-scaling list that distinguishes base characters, dimensional variants and transformed states. Its rankings are reference information rather than a list of fights shown in the excerpts.',
 {'Source':'Master Reference, section V','Tiers':'Six','Listed positions':'Nineteen'},
 [('Human and enhanced tiers','The first tier lists Gureisu, normal Grace and retired Rohan 2531. The enhanced tier places Lyra above that baseline through Prime Rohan’s borrowed soul and martial arts.'),('Operatives and awakened fighters','The operative tier lists Prime Miku, Rohan 2514, base Candice, Ayato 2514 and base Prime Rohan in that order. The awakened tier then lists Prime Ayato, awakened Grace and dormant Blood Lust Grace.'),('Apex states','The boss tier lists base Kagura, True Blood Lust Grace, Anti-Terror Grace, Berserk Rohan / Batsu Takeover and final-form Kagura. Its prose notes that some rankings depend on range, healing, tactics or proximity rather than a single universal metric.'),('Universal threats','The final tier places Prime Batsu above the ordinary protagonists and Oblivion at the top. Do not assign an unlisted character a new numerical ranking or treat different Grace states as simultaneously active.')],
 [('reference','V, all nineteen positions')])
# Terminology and mechanics.
add('shizen-energy','Shizen Energy','term',[MAIN,PM],'Natural energy / all dimensions','Life force accessed through spiritual harmony',
 'Shizen Energy is the natural life force flowing through living beings and nature. Yue Ming teaches Rohan’s group to sense and direct it through meditation and harmony of body, mind and soul.',
 {'Classes':'Tatakai, Mamori and Chiryo','Renewal':'Ordinary reserves recover through sleep','Emergency cost':'Converting life energy shortens life'},
 [('Practice','The manual gives awakening, flow control and resonance as stages of mastery. Users learn to move energy into specific body parts or weapons and eventually harmonise with their dimension.'),('Multiple souls','Rohan has difficulty because his body contains Rohan, Gyaku and Batsu. Their disagreement obstructs the synchronization required for controlled use. The main manual gives Rohan a healing affinity even though the ending also shows a green energy blade.')],
 [('isekai','Chapter 13; Shizen-Energy Manual pp. 88–90; Chapter 14'),('possessed','Chapter 2')],['Shizen-Energy'])
for slug,title,focus,users,detail in [
 ('tatakai','Tatakai','Combat and physical enhancement','Yue Ming, Ayato, Issei and Red Army elites','Users can coat bodies or weapons in energy, increase speed and perform elemental strikes. Yue’s red aura demonstration breaks a board that her unaided strike could not break.'),
 ('mamori','Mamori','Protection, barriers and environmental control','Yue Ming is listed for protective applications','The manual describes translucent energy shields and hardening the skin against steel. Specialisation does not mean that every listed user is restricted to only one application.'),
 ('chiryo','Chiryo','Healing, restoration and stabilisation','Gureisu and Rohan’s natural affinity','The manual describes closing wounds, neutralising poison and restoring stamina. Gureisu demonstrates a warm green aura. Possessed Mind later shows Rohan restoring Grace’s depleted stamina after her regeneration has already repaired her wounds.'),
]:
 add(slug,title,'term',[MAIN]+([PM] if slug=='chiryo' else []),'Shizen classification',focus,
  f'{title} is one of the three named classes of Shizen mastery, focused on {focus.lower()}.',
  {'System':'Shizen Energy','Listed users':users},
  [('Role and examples',detail),('Naming','Gureisu suggests the names Tatakai, Mamori and Chiryo while Yue explains combat, defence and healing during the group’s training.')],
  [('isekai','Chapter 13; Shizen-Energy Manual pp. 88–90')]+([('possessed','Chapter 2')] if slug=='chiryo' else []))
add('cursed-eye','Cursed Eye','term',[MAIN,BY,PM],'Dimensional ability','Glowing blue eye associated with painful dimensional travel',
 'The Cursed Eye is the blue-glowing power Ayato identifies as enabling Rohan’s dimensional movement. Its manifestations are painful, and Rohan initially has little control over when he is displaced.',
 {'Observed effects':'Displacement and oval portals','Related bearer':'Norah','Control':'Emotion and intense concentration; initially unreliable'},
 [('Discovery and portal focus','Rohan vanishes from Restaurant Azuma and later learns to open a portal by intensely concentrating on Gureisu. Possessed Mind demonstrates that an intended destination can still lead to a different reality.'),('Unresolved details','The supplied manuscript alternates between left-eye and right-eye descriptions. The article therefore does not fix a side as settled canon. Norah reports a similar glowing blue eye and pain, but the available chapters do not explain its inheritance or full operation.')],
 [('isekai','Chapters 1, 6–10'),('becoming','Chapters 2–3'),('possessed','Chapter 1')],['blue eye'])
add('dimensional-portals','Dimensional portals','term',[MAIN,PM,BY],'Multiversal travel','Oval windows connecting realities',
 'Dimensional portals appear as openings through which travellers and their belongings can pass. Rohan’s blue-eye ability creates them, while other beings also demonstrate openings with different visual effects.',
 {'Rohan’s focus':'Strong concentration on a person or destination','Observed risk':'Misdirected destinations','Scientific attempt':'The Ruined-Dimension’s failed portal experiment'},
 [('Travel and misdirection','The main-story return portal reaches Gureisu’s bedroom in Yamato. The analogous Possessed Mind attempt reaches a modern-looking reality instead. Kagura later escapes through a dark opening beneath her.'),('Limits','A portal’s appearance alone does not establish that it is powered by Shizen or the Cursed Eye. The sources do not supply one complete set of rules covering every traveller or the scientists’ failed experiment.')],
 [('isekai','Chapters 7–10, 12.5 and 14'),('possessed','Chapters 1–2')])
add('body-mind-soul','Body, mind and soul','term',[MAIN,BY],'Spiritual mechanics','The harmony underlying Shizen and meditation',
 'Yue Ming teaches that a healthy person consists of body, mind and soul in harmony. She distinguishes the conscious mind from the spiritual self that extends beyond the body.',
 {'Teacher':'Yue Ming','Practical method':'Meditation','Complication':'Several souls sharing Rohan’s body'},
 [('Synchronization','Shizen use requires the body to align with the soul. Yue argues that Rohan’s body cannot readily choose among three independent souls, explaining why ordinary meditation is insufficient.'),('Continuation','In Becoming You, meditation quiets Lyra’s physical surroundings and brings her into contact with Rohan’s soul. The excerpt demonstrates access to a mental space but does not yet explain the full cosmology of souls.')],
 [('isekai','Chapter 13'),('becoming','Chapters 3–4')],['soul synchronization'])
add('trinity-key','Trinity Key','term',[BY],'Becoming You reference outline','DNA, soul and body combined to bridge dimensions',
 'The Trinity Key is the master reference’s name for a dimensional bridge combining Norah’s DNA, Rohan’s soul and Lyra’s neutral body.',
 {'DNA':'Norah','Soul':'Original Rohan','Body':'Lyra Hartwell','Source status':'Reference-only mechanism'},
 [('Narrative boundary','The supplied Becoming You chapters establish contact among the three people and Lyra’s access to the mind realm. They do not yet narrate the use, assembly or consequences of the Trinity Key.')],
 [('reference','I: Becoming You'),('becoming','Prologue; Chapters 1–4')])
add('vessel-link','Vessel link','term',[BY],'Becoming You','Lyra’s bodily connection to Rohan’s soul',
 'The Vessel link describes Lyra’s role as the host for the Original Rohan’s surviving soul. The reference uses that connection to explain her borrowed combat ability.',
 {'Vessel':'Lyra Hartwell','Linked soul':'Rohan Nakamura','Shown effects':'Voice, borrowed movement and meditation contact'},
 [('Evidence in the excerpt','Lyra experiences a voice telling her to dodge Meredith and moves with unlearned precision. She later reaches a mental void where Rohan waits. The guide calls her body neutral and makes it one component of the Trinity Key.')],
 [('becoming','Chapters 1–4'),('reference','I; V')],['Vessel'])
add('nakamura-heirloom','Nakamura heirloom','term',[MAIN,BY],'Nakamura family / counterpart connection','Silver stone covered in blue marble',
 'Rohan’s heirloom is a necklace described as a silver rock covered in blue marble, given by his father when he was twelve. A matching object in Norah’s photograph becomes a key clue for Lyra.',
 {'Original owner shown':'Rohan Nakamura','Gift from':'His father','Counterpart clue':'Object on Norah’s desk'},
 [('Emotional and investigative value','Rohan keeps it as a bond to his missing father. Lyra recognises the shape from her dream while browsing Norah’s profile. The sources do not establish that the object itself causes travel or is a proven magical artefact.')],
 [('isekai','Rohan character sheet; Chapter 8'),('becoming','Prologue')])
add('grace-forms','Grace’s forms','term',[PM],'Possessed Mind / master reference','Timed awakening and later reference-listed transformations',
 'Grace’s forms are the distinct combat states described in Possessed Mind and its master reference. The excerpt shows a powered state ended by replacing her eyepatch; the guide names several later states.',
 {'Normal':'Human-baseline power in the reference; blue-and-pink attire in the excerpt','Awakened':'Ten-minute demon timer in the guide','Later states':'Dormant Blood Lust, True Blood Lust and Anti-Terror'},
 [('Shown in the manuscript','Grace repeatedly counts down her remaining time. Her injuries regenerate, but she urgently needs her eyepatch back and becomes exhausted after reverting. Candice distinguishes this vulnerability from dying.'),('Reference-listed states','Awakened Grace is powerful but tactically rash. Dormant Blood Lust is described as more manipulative. True Blood Lust has strong healing and limited self-control, while Anti-Terror is a love-purified state whose strength depends on Rohan’s proximity. These later transformations are outline material, not separate fights shown in the supplied chapters.')],
 [('possessed','Chapter 2'),('reference','V')])
add('kitsune-yokai','Kitsune and Yokai','term',[MAIN],'Yamato-Dimension','Supernatural beings hiding from Kuro’s regime',
 'Kitsune are fox spirits among the Yokai of Yamato. Gureisu is a half-Kitsune with fox ears, two tails and the ability to conceal those features.',
 {'Example':'Gureisu','Abilities shown':'Shape-shifting; strong natural Shizen affinity','Social condition':'Persecution under Kuro'},
 [('Survival under the regime','Kuro’s persecution makes non-human ancestry dangerous, especially within the royal line. Gureisu asks her companions to keep her identity secret.'),('Species distinction','The cat-eared Grace of Possessed Mind is explicitly distinguished from the fox-spirit Gureisu. Similar ears or a resemblance do not establish that both have the same species or personal history.')],
 [('isekai','Chapters 1, 5 and 12; Gureisu sheet; Yamato guide'),('possessed','Chapters 1–2')],['Kitsune','Yokai'])
# The catalogue is a source-backed import, never a public runtime fallback.
assert len({e['slug'] for e in entries})==len(entries)
for entry in entries:
 assert entry['sections'] and entry['sourceRefs']
 assert all(section['heading'] and section['content'] for section in entry['sections'])
pack={
 'version':1,
 'description':'Editorial extraction of every supplied text and the supplied JPEG. Primary narrative and reference-only developments are distinguished in each article.',
 'sourceInventory':SOURCES,
 'editorialNotes':[
  'Gureisu and Grace are distinct; legacy grace-gureisu slug is retained for Gureisu to preserve links.',
  'Prime Rohan/Ayato, 2514 variants and Rohan 2531 have separate entries.',
  'Yue Ming and Yue Mei are not merged; familiarity is not proof of identity.',
  'The Cursed Eye changes side in the supplied prose; no laterality is invented.',
  'The Ruined-Dimension guide’s centuries-old disaster conflicts with Ayato’s direct family recollection; no invented chronology resolves it.',
  'Becoming You contains an editorial preamble and duplicated dialogue in the provided excerpt; these are not treated as in-universe lore.',
  'Miku: Reborn stops during the bakery argument; completed activation and a Teto battle are not claimed as scenes in the excerpt.',
  'Generic unlabelled relatives remain unnamed; pop-culture jokes are not treated as WCU cast appearances.',
  'Universe codes absent from the source remain descriptive rather than inheriting unverified numeric designations from the old seed.'
 ],
 'images':[{'entrySlug':'possessed-mind','source':'cover','asset':'assets/wiki/lore/possessed-mind.jpg','category':'lore','storagePath':'lore/possessed-mind.jpg','mimeType':'image/jpeg'}],
 'entries':entries,
}
content=ROOT/'content/source-library.json';content.write_text(json.dumps(pack,ensure_ascii=False,indent=2)+'\n')
report=['# Source extraction inventory','',f"{len(entries)} source-backed articles: "+', '.join(f'{v} {k}' for k,v in sorted(Counter(e['category'] for e in entries).items()))+'.','',
 'Read every supplied text in full. Narrative summaries cover only the available chapters. Each article includes source locators, and the JSON inventory records file hashes.','',
 'The original cover is copied unchanged to `assets/wiki/lore/possessed-mind.jpg` and assigned to `possessed-mind`. The admin importer also uploads it to Supabase Storage.','',
 '## Continuity decisions','']+['- '+n for n in pack['editorialNotes']]+['','## Articles','', '| Entry | Category | Source files |','| --- | --- | --- |']
for e in entries:
 report.append(f"| [{e['title']}](https://wcu.weebokage.com/#/wiki/{e['slug']}) | {e['category']} | "+', '.join(sorted({SOURCES[r['source']]['file'] for r in e['sourceRefs']}))+' |')
(ROOT/'content/SOURCE-REPORT.md').write_text('\n'.join(report)+'\n')
print(f'Built {len(entries)} articles:',dict(Counter(e['category'] for e in entries)))
# Standalone SQL: schema + safe content upsert. Images initially use the deployed
# asset URL; the admin source importer subsequently copies bytes into Storage.
def row(e):
 return dict(slug=e['slug'],title=e['title'],aliases=e['aliases'],category=e['category'],stories=e['stories'],universe_code=e['universeCode'],subtitle=e['subtitle'],image_url=e['image'],infobox=e['infobox'],summary=e['summary'],sections=e['sections'])
legacy={e['slug']:row(e) for e in json.loads((ROOT/'content/legacy-seed.json').read_text())}
payload=json.dumps([row(e) for e in entries],ensure_ascii=False,separators=(',',':'))
baselines=json.dumps(legacy,ensure_ascii=False,separators=(',',':'))
assert '$wcu_entries$' not in payload and '$wcu_legacy$' not in baselines
columns='slug,title,aliases,category,stories,universe_code,subtitle,image_url,infobox,summary,sections'
updates=',\n '.join(f'{name}=excluded.{name}' for name in columns.split(',') if name not in ('slug','image_url'))
sql='''-- GENERATED by scripts/build_source_library.py; do not hand-edit.
-- Run the entire file in Supabase SQL Editor. It creates the schema if needed.
-- Inserts all source-backed entries; only untouched ORIGINAL seed articles are corrected.
-- Manually edited articles and existing uploaded images are preserved.
-- The cover uses the deployed assets/wiki/lore/possessed-mind.jpg URL until the
-- admin action "Quellenbibliothek importieren" uploads its bytes to Storage.
\n'''+(ROOT/'supabase/schema.sql').read_text()+f'''

begin;
insert into public.wiki_entries as existing ({columns})
select {columns} from jsonb_to_recordset($wcu_entries${payload}$wcu_entries$::jsonb)
as source(slug text,title text,aliases text[],category text,stories text[],universe_code text,subtitle text,image_url text,infobox jsonb,summary text,sections jsonb)
on conflict (slug) do update set
 {updates},
 image_url=case when existing.image_url='' or existing.image_url like 'https://placehold.co/%'
  then excluded.image_url else existing.image_url end
where (to_jsonb(existing)-'id'-'updated_at'-'image_url') =
 (($wcu_legacy${baselines}$wcu_legacy$::jsonb -> existing.slug)-'image_url');
commit;
'''
(ROOT/'supabase/import_sources.sql').write_text(sql)
print('Built standalone SQL import (schema + 102 source entries; safe original-seed corrections).')
