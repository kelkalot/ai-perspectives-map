"""
seed_careers.py — career paths: where each person is now and where they were before.

Writes data/careers.csv (one row per person-organization stint), sets people.csv current_org_id / role /
prior_affiliations from it, and regenerates the works_at / formerly_at edges in edges.csv.
Run after seed_data.py and seed_claims.py. Organizations and people themselves live in seed_data.py:
a stint may only name a person and an organization that exist there.

Rules (checked below; the script stops without writing if one is broken):
  - rows for one person are in chronological order, oldest first, and the `current` stint is the last row
  - exactly one `current` stint per person (or none if the present employer is unknown)
  - a second role held at the same time (a professorship next to a company, a board seat) is `concurrent`,
    never a second `current` and never `former`
  - public professional information only: organization bios, papers, press, personal/academic sites. No LinkedIn.

kind: current | concurrent | former.  confidence: verified (the page in evidence_url was opened and states it) | memory.
people.csv follows from this table: current_org_id and role come from the `current` stint, prior_affiliations from
the `former` ones, and a person's confidence / evidence_url are those of the `current` stint.
"""
import csv, os, sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data"); TODAY = date.today().isoformat()

def load(n):
    with open(os.path.join(DATA, n), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
def save(n, rows, fields):
    with open(os.path.join(DATA, n), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

# ---- career stints: person, org, role, start, end, kind, confidence, evidence_url   (oldest first per person)
careers = [
    # -- C1 Measurement and safety ecosystem
    ("P_BARNES", "O_GOOGLE", "DeepMind (scaling-laws research with DeepMind's Chief Scientist)", "", "", "former", "verified", "https://metr.org/team/beth-barnes/"),
    ("P_BARNES", "O_OPENAI", "Researcher (safety targets; scalable oversight evaluations)", "", "", "former", "verified", "https://metr.org/team/beth-barnes/"),
    ("P_BARNES", "O_ARC", "Lead, ARC Evals", "2022", "2023", "former", "verified", "https://metr.org/blog/2023-09-19-spin-out-announcement/"),
    ("P_BARNES", "O_METR", "Founder, CEO", "2023", "", "current", "verified", "https://metr.org/about"),
    ("P_KWA", "O_MIRI", "Staff (worked at MIRI)", "", "", "former", "verified", "https://metr.org/team/thomas-kwa/"),
    ("P_KWA", "O_METR", "Technical Staff", "", "2026-08", "former", "verified", "https://metr.org/team/thomas-kwa/"),
    ("P_KWA", "O_OPENAI", "Researcher, measuring and modeling recursive self-improvement", "2026-08", "", "current", "memory", "https://www.lesswrong.com/posts/Zr37dY5YPRT6s56jY/thomas-kwa-s-shortform/comment/Pwc2SmyPi9u3maSsd"),
    ("P_WEST", "O_METR", "Technical Staff (co-lead, time-horizon paper)", "", "", "former", "verified", "https://metr.org/team/ben-west/"),
    ("P_VONARX", "O_METR", "Technical Staff (adversarial stress-testing)", "", "2026", "former", "verified", "https://metr.org/team/sydney-von-arx/"),
    ("P_REIN", "O_NYU", "Researcher (created GPQA)", "", "", "former", "verified", "https://metr.org/team/david-rein/"),
    ("P_REIN", "O_METR", "Technical Staff", "", "", "current", "verified", "https://metr.org/about"),
    ("P_CLYMER", "O_METR", "Technical Staff (threat modeling)", "", "", "former", "verified", "https://metr.org/team/josh-clymer/"),
    ("P_CLYMER", "O_REDWOOD", "Researcher (safety cases; control)", "2025", "", "former", "verified", "https://www.redwoodresearch.org/team/joshua-clymer"),
    ("P_COTRA", "O_OPENPHIL", "Several roles; led technical AI safety program (2024); AI giving strategy (2025)", "", "", "former", "verified", "https://metr.org/team/ajeya-cotra/"),
    ("P_COTRA", "O_METR", "Technical Staff (threat modeling, loss-of-control risk assessment)", "", "", "current", "verified", "https://metr.org/about"),
    ("P_PAINTER", "O_METR", "President", "", "", "current", "verified", "https://metr.org/about"),
    ("P_SEVILLA", "O_EPOCH", "CEO; board member", "", "", "current", "verified", "https://epoch.ai/about/team"),
    ("P_IRVING", "O_GOOGLE", "Co-led N2Formal neural theorem proving, Google Brain", "", "", "former", "verified", "https://lawzero.org/en/team/geoffrey-irving"),
    ("P_IRVING", "O_OPENAI", "Led the Reflection Team", "", "", "former", "verified", "https://lawzero.org/en/team/geoffrey-irving"),
    ("P_IRVING", "O_GOOGLE", "Led the Scalable Alignment Team, DeepMind (left by 2024; end year inferred, not stated)", "", "", "former", "verified", "https://www.aisi.gov.uk/blog/why-i-joined-aisi---geoffrey-irving"),
    ("P_IRVING", "O_AISI", "Research Director (2024), then Chief Scientist", "2024", "2026", "former", "verified", "https://lawzero.org/en/team/geoffrey-irving"),
    ("P_IRVING", "O_RESOLUTION", "Co-founder and Chief Scientist", "2026", "", "current", "verified", "https://lawzero.org/en/team/geoffrey-irving"),
    ("P_KORBAK", "O_NYU", "Visiting researcher (with Perez, Bowman, Cho)", "", "", "former", "verified", "https://tomekkorbak.com/"),
    ("P_KORBAK", "O_FARAI", "Researcher (with Perez and Bowman; aligning LMs with human preferences)", "", "", "former", "verified", "https://www.far.ai/author/tomasz-korbak"),
    ("P_KORBAK", "O_ANTHROPIC", "Honesty post-training", "", "", "former", "verified", "https://tomekkorbak.com/"),
    ("P_KORBAK", "O_AISI", "Research Scientist (AI control, safety cases)", "", "", "former", "verified", "https://www.aisi.gov.uk/people/tomek-korbak"),
    ("P_BEAUMONT", "O_GCHQ", "Chief AI Officer", "", "2025", "former", "verified", "https://www.gov.uk/government/people/adam-beaumont"),
    ("P_BEAUMONT", "O_AISI", "Interim Director", "2025-09", "2026-08", "former", "verified", "https://www.transformernews.ai/p/exclusive-uk-aisi-hires-gchq-chief-adam-beaumont"),
    ("P_BEAUMONT", "O_GCHQ", "Returned to a previous position (role not stated)", "2026-08", "", "current", "verified", "https://uktech.news/ai/ai-security-institute-adds-new-executives-to-top-team-20260821"),
    ("P_HOBBHAHN", "O_APOLLO", "CEO / Co-Founder", "2023", "", "current", "verified", "https://www.apolloresearch.ai/team"),
    ("P_BALESNI", "O_APOLLO", "Research Scientist; founding member", "2023", "", "former", "verified", "https://mikitabalesni.com/"),
    ("P_MEINKE", "O_APOLLO", "Head of Research", "", "", "current", "verified", "https://www.apolloresearch.ai/team"),
    ("P_SHLEGERIS", "O_MIRI", "Research and outreach", "", "", "former", "verified", "https://podcast.clearerthinking.org/episode/108/buck-shlegeris-taking-pleasure-in-being-wrong/"),
    ("P_SHLEGERIS", "O_REDWOOD", "CTO (2021), now CEO", "2021", "", "current", "verified", "https://www.redwoodresearch.org/team"),
    ("P_GREENBLATT", "O_REDWOOD", "Chief Scientist", "", "2026", "former", "verified", "https://metr.org/team/ryan-greenblatt/"),
    ("P_GREENBLATT", "O_METR", "Technical Staff (investigations and risk assessment)", "2026", "", "current", "verified", "https://metr.org/about"),
    ("P_KOKOTAJLO", "O_OPENAI", "Governance researcher", "2022", "2024", "former", "verified", "https://fortune.com/2024/08/26/openai-agi-safety-researchers-exodus/"),
    ("P_KOKOTAJLO", "O_AIIMPACTS", "Contributor (listed as past contributor; before OpenAI, memory)", "", "", "former", "verified", "https://aiimpacts.org/about/"),
    ("P_KOKOTAJLO", "O_AIFP", "Executive Director", "", "", "current", "verified", "https://www.aifutures.org/about"),
    ("P_CHRISTIANO", "O_OPENAI", "Led alignment research (language model alignment team)", "2017", "2021", "former", "verified", "https://openai.com/index/paul-christiano-joins-openai-foundation-board/"),
    ("P_CHRISTIANO", "O_AIIMPACTS", "Contributor (listed as past contributor; co-founder per memory)", "", "", "former", "verified", "https://aiimpacts.org/about/"),
    ("P_CHRISTIANO", "O_ARC", "Founder; executive director (ARC team page still lists him)", "2021", "", "concurrent", "verified", "https://www.alignment.org/team/"),
    ("P_CHRISTIANO", "O_OPENAI", "OpenAI Foundation Board member; Safety and Security Committee; non-voting observer on OpenAI Group PBC board", "2026-09", "", "concurrent", "verified", "https://openai.com/index/paul-christiano-joins-openai-foundation-board/"),
    ("P_CHRISTIANO", "O_CAISI", "Head of AI Safety (US AISI, from Apr 2024); now Senior Technical Advisor (CAISI/CAISSI)", "2024", "", "current", "verified", "https://openai.com/index/paul-christiano-joins-openai-foundation-board/"),
    ("P_BENGIO", "O_UDEM", "Full Professor of Computer Science", "", "", "concurrent", "verified", "https://lawzero.org/en/team/yoshua-bengio"),
    ("P_BENGIO", "O_MILA", "Founder and Scientific Advisor", "", "", "concurrent", "verified", "https://lawzero.org/en/team/yoshua-bengio"),
    ("P_BENGIO", "O_LAWZERO", "Co-President and Scientific Director", "2025-06", "", "current", "verified", "https://lawzero.org/en/news/yoshua-bengio-launches-lawzero-new-nonprofit-advancing-safe-design-ai"),
    ("P_BENTON", "O_AISI", "Founding member of the technical team", "", "", "former", "verified", "https://metr.org/team/joe-benton/"),
    ("P_BENTON", "O_ANTHROPIC", "Alignment team; managed a scalable-oversight research group", "", "2026", "former", "verified", "https://www.nbcnews.com/tech/security/two-ai-researchers-leave-anthropic-google-safety-concerns-rcna597086"),
    ("P_BENTON", "O_METR", "Technical Staff (alignment assessments)", "2026", "", "current", "verified", "https://metr.org/about"),
    ("P_ENGELS", "O_MIT", "PhD student, mechanistic interpretability (Tegmark group)", "", "", "former", "verified", "https://metr.org/team/josh-engels/"),
    ("P_ENGELS", "O_GOOGLE", "AGI safety team, Google DeepMind", "", "2026", "former", "verified", "https://metr.org/team/josh-engels/"),
    ("P_ENGELS", "O_METR", "Technical Staff (alignment assessments, incident investigations)", "2026", "", "current", "verified", "https://metr.org/about"),
    ("P_DEZOETE", "O_CABINET_OFFICE", "Non-Executive Board Member", "2020", "2024", "former", "verified", "https://www.gov.uk/government/people/henry-de-zoete"),
    ("P_DEZOETE", "O_NO10", "Adviser to the Prime Minister and Deputy Prime Minister on AI", "2023", "2024", "former", "verified", "https://www.gov.uk/government/people/henry-de-zoete"),
    ("P_DEZOETE", "O_DSIT", "Investment and AI Adviser", "2026-03", "2026-08", "former", "verified", "https://www.gov.uk/government/people/henry-de-zoete"),
    ("P_DEZOETE", "O_AISI", "Director", "2026-08", "", "current", "verified", "https://www.gov.uk/government/people/henry-de-zoete"),
    ("P_LEUNG", "O_OPENAI", "Led the Governance team (left by Oct 2023; end not stated)", "", "", "former", "verified", "https://www.aisi.gov.uk/about"),
    ("P_LEUNG", "O_AISI", "Chief Technology Officer (joined Oct 2023; CTO by May 2024)", "2023-10", "2026-09", "former", "verified", "https://www.aisi.gov.uk/blog/fourth-progress-report"),
    ("P_LEUNG", "O_NO10", "Prime Minister's Adviser on AI (end Sep 2026 per gov.uk 23 Sep 2026)", "2025-08", "2026-09", "former", "verified", "https://www.transformernews.ai/p/exclusive-uk-aisi-hires-gchq-chief-adam-beaumont"),
    ("P_LEUNG", "O_AISI", "Vice-Chair; Security Advisor to the AI Taskforce", "2026-10", "", "current", "verified", "https://www.gov.uk/government/news/dr-jade-leung-appointed-vice-chair-of-the-ai-security-institute-and-security-advisor-to-the-ai-taskforce"),
    ("P_ILOTT", "O_NO10", "Deputy Principal Private Secretary to the Prime Minister (domestic affairs, No10 Private Office)", "", "2023", "former", "verified", "https://www.gov.uk/government/publications/frontier-ai-taskforce-first-progress-report/frontier-ai-taskforce-first-progress-report"),
    ("P_ILOTT", "O_AISI", "Director, Frontier AI Taskforce; founding Director of AISI", "2023", "2025", "former", "verified", "https://www.gov.uk/government/publications/frontier-ai-taskforce-first-progress-report/frontier-ai-taskforce-first-progress-report"),
    ("P_ILOTT", "O_DSIT", "Interim Director General, Artificial Intelligence; then Director General, Emerging Technology and AI", "2025", "2026-07", "former", "verified", "https://www.gov.uk/government/people/ollie-ilott"),
    ("P_ILOTT", "O_CABINET_OFFICE", "Director General for Artificial Intelligence, OPMC; head of the PM's AI Taskforce", "2026-07", "", "current", "verified", "https://www.gov.uk/government/people/ollie-ilott"),
    ("P_BURNIKELL", "O_CABINET_OFFICE", "Cabinet Office Supply Chains Unit; No. 10 and Cabinet Office COVID-19 Taskforce", "", "", "former", "verified", "https://www.gov.uk/government/people/nate-burnikell"),
    ("P_BURNIKELL", "O_AISI", "Head of Safety, Foundation Model Taskforce; Deputy Director, Research Unit; Chief Strategy Officer (Aug 2026); Director of Research", "2023", "", "current", "verified", "https://www.aisi.gov.uk/about"),
    ("P_WIJK", "O_METR", "Chief Scientist", "", "", "current", "verified", "https://metr.org/about"),
    ("P_RUSH", "O_METR", "Chief Programs Officer", "", "", "current", "verified", "https://metr.org/about"),
    ("P_SAUROUS", "O_GOOGLE", "Principal Research Scientist and Director", "", "", "former", "verified", "https://metr.org/team/rif-a-saurous/"),
    ("P_SAUROUS", "O_METR", "CTO", "2026", "", "current", "verified", "https://metr.org/september-2026-progress-report.pdf"),
    ("P_BHATT", "O_REDWOOD", "Chief Scientist", "", "", "current", "verified", "https://www.redwoodresearch.org/team"),
    ("P_LIFLAND", "O_AIFP", "Research Lead", "", "", "current", "verified", "https://www.aifutures.org/about"),
    ("P_LARSEN", "O_MIRI", "AI safety research", "", "", "former", "verified", "https://www.aifutures.org/about"),
    ("P_LARSEN", "O_AIFP", "Research Lead", "", "", "current", "verified", "https://www.aifutures.org/about"),
    ("P_DEAN", "O_AIFP", "Researcher", "", "", "current", "verified", "https://www.aifutures.org/about"),
    ("P_MANGLA", "O_AIFP", "Managing Director", "", "", "current", "verified", "https://www.aifutures.org/about"),
    ("P_HENDRYCKS", "O_CAIS", "Executive & Research Director", "", "", "current", "verified", "https://safe.ai/about"),
    ("P_GRACE", "O_AIIMPACTS", "Co-founder and Lead Researcher", "2014", "", "current", "verified", "https://aiimpacts.org/about/"),
    # -- C2 AI as normal technology
    ("P_NARAYANAN", "O_KNIGHT", "Visiting senior researcher", "2022", "2023", "former", "verified", "https://www.cs.princeton.edu/~arvindn/"),
    ("P_NARAYANAN", "O_PRINCETON_CITP", "Professor of Computer Science; Director, CITP", "", "", "current", "verified", "https://www.cs.princeton.edu/~arvindn/"),
    ("P_KAPOOR", "O_PRINCETON_CITP", "PhD student (computer science)", "", "2026-07", "former", "verified", "https://www.cs.princeton.edu/~sayashk/"),
    ("P_KAPOOR", "O_STABL", "Founder (incoming Assistant Professor, UC Berkeley School of Information, from 2027-07)", "2026", "", "current", "verified", "https://www.cs.princeton.edu/~sayashk/"),
    ("P_MMITCHELL", "O_SFI", "Professor", "", "", "current", "verified", "https://www.santafe.edu/people/profile/melanie-mitchell"),
    ("P_KAMBHAMPATI", "O_ASU", "Professor", "", "", "current", "verified", "https://rakaposhi.eas.asu.edu/"),
    ("P_KANG", "O_BERKELEY", "Postdoctoral researcher (Sky lab)", "", "", "former", "verified", "https://ddkang.github.io/"),
    ("P_KANG", "O_UIUC", "Assistant Professor of Computer Science", "", "", "current", "verified", "https://ddkang.github.io/"),
    ("P_FARRELL", "O_JHU", "SNF Agora Institute / SAIS", "", "", "current", "verified", "https://alisongopnik.com/Papers_Alison/science.adt9819.pdf"),
    ("P_GOPNIK", "O_BERKELEY", "Professor of Psychology", "", "", "current", "verified", "https://alisongopnik.com/Papers_Alison/science.adt9819.pdf"),
    ("P_SHALIZI", "O_SFI", "Santa Fe Institute affiliation on the Science paper (also Gopnik, J. Evans)", "", "", "concurrent", "verified", "https://alisongopnik.com/Papers_Alison/science.adt9819.pdf"),
    ("P_SHALIZI", "O_CMU", "Statistics & Data Science / Machine Learning", "", "", "current", "verified", "https://alisongopnik.com/Papers_Alison/science.adt9819.pdf"),
    ("P_WITKIN", "O_NYU", "Research Scientist, NYU Stern Tech and Society Lab", "", "", "current", "verified", "https://www.transformernews.ai/p/against-the-metr-graph-coding-capabilities-software-jobs-task-ai"),
    # -- C3 Economists
    ("P_ACEMOGLU", "O_MIT", "Institute Professor", "", "", "current", "verified", "https://economics.mit.edu/people/faculty/daron-acemoglu"),
    ("P_BRYNJOLFSSON", "O_MIT", "Professor (MIT Sloan; Initiative on the Digital Economy)", "", "2020", "former", "verified", "https://digitaleconomy.stanford.edu/people/erik-brynjolfsson/"),
    ("P_BRYNJOLFSSON", "O_SDEL", "Director", "2020", "", "current", "verified", "https://digitaleconomy.stanford.edu/about/"),
    ("P_AUTOR", "O_MIT", "Professor, Department of Economics", "", "", "current", "verified", "https://www.nber.org/system/files/working_papers/w32140/w32140.pdf"),
    ("P_GIMBEL", "O_YALE_BUDGETLAB", "Executive Director", "", "", "current", "verified", "https://budgetlab.yale.edu/sites/default/files/page_to_pdf/1154/publication_1154.pdf"),
    ("P_KINDER", "O_BROOKINGS", "Senior Fellow, Brookings Metro", "", "", "current", "verified", "https://budgetlab.yale.edu/sites/default/files/page_to_pdf/1154/publication_1154.pdf"),
    ("P_COVELLO", "O_GOLDMAN", "Head of Global Equity Research", "", "", "current", "verified", "https://www.goldmansachs.com/images/migrated/insights/pages/gs-research/gen-ai--too-much-spend,-too-little-benefit-/TOM_AI%202.0_ForRedaction.pdf"),
    ("P_BRIGGS", "O_GOLDMAN", "Senior global economist", "", "", "current", "verified", "https://www.goldmansachs.com/images/migrated/insights/pages/gs-research/gen-ai--too-much-spend,-too-little-benefit-/TOM_AI%202.0_ForRedaction.pdf"),
    ("P_CAHN", "O_SEQUOIA", "Partner", "", "", "current", "verified", "https://www.sequoiacap.com/people/david-cahn/"),
    # -- C4 Technical dissenters on the paradigm
    ("P_LECUN", "O_META_FAIR", "Director of AI Research (from late 2013); VP and Chief AI Scientist", "2013", "2025-12", "former", "verified", "https://www.engadget.com/ai/metas-chief-ai-scientist-is-leaving-the-company-after-12-years-224325268.html"),
    ("P_LECUN", "O_NYU", "Professor; now Jacob T. Schwartz Professor of CS, Data Science, Neural Science and ECE", "2003", "", "concurrent", "verified", "http://yann.lecun.com/"),
    ("P_LECUN", "O_AMI", "Co-founder; Executive Chairman", "2025-11", "", "current", "verified", "https://techcrunch.com/2026/01/23/whos-behind-ami-labs-yann-lecuns-world-model-startup/"),
    ("P_LEBRUN", "O_META_FAIR", "Worked at FAIR under LeCun (after Facebook acquired his startup Wit.ai)", "", "", "former", "verified", "https://techcrunch.com/2026/01/23/whos-behind-ami-labs-yann-lecuns-world-model-startup/"),
    ("P_LEBRUN", "O_AMI", "CEO", "2026", "", "current", "verified", "https://techcrunch.com/2026/03/09/yann-lecuns-ami-labs-raises-1-03-billion-to-build-world-models/"),
    ("P_CHOLLET", "O_GOOGLE", "Software engineer; created Keras", "2015", "2024-11", "former", "verified", "https://techcrunch.com/2025/01/15/ai-researcher-francois-chollet-founds-a-new-ai-lab-focused-on-agi"),
    ("P_CHOLLET", "O_NDEA", "Co-founder", "2025-01", "", "concurrent", "verified", "https://techcrunch.com/2025/01/15/ai-researcher-francois-chollet-founds-a-new-ai-lab-focused-on-agi"),
    ("P_CHOLLET", "O_ARCPRIZE", "Co-founder; Board Member; creator of ARC-AGI", "2024", "", "current", "verified", "https://arcprize.org/about"),
    ("P_KNOOP", "O_ZAPIER", "Co-founder; President (led engineering and product), later head of AI; remains a board member", "2011", "2025-01", "former", "verified", "https://techcrunch.com/2025/01/15/ai-researcher-francois-chollet-founds-a-new-ai-lab-focused-on-agi"),
    ("P_KNOOP", "O_NDEA", "Co-founder", "2025-01", "", "concurrent", "verified", "https://techcrunch.com/2025/01/15/ai-researcher-francois-chollet-founds-a-new-ai-lab-focused-on-agi"),
    ("P_KNOOP", "O_ARCPRIZE", "Co-founder; Board Member", "2024", "", "current", "verified", "https://arcprize.org/about"),
    ("P_MARCUS", "O_NYU", "Professor of Psychology and Neural Science (now Emeritus)", "", "", "former", "verified", "http://garymarcus.com/"),
    ("P_MARCUS", "O_GEOMETRIC_INTEL", "Founder (company acquired by Uber)", "2014", "2016", "former", "memory", "http://garymarcus.com/"),
    ("P_MARCUS", "O_ROBUSTAI", "Founder", "2019", "", "former", "memory", "http://garymarcus.com/"),
    ("P_KOLLER", "O_SAARLAND", "Professor of Computational Linguistics", "", "", "current", "verified", "https://www.coli.uni-saarland.de/~koller/"),
    ("P_SUTTON", "O_UALBERTA", "Professor of Computing Science", "", "", "current", "verified", "http://www.incompleteideas.net/"),
    ("P_BROOKS", "O_MIT", "Robotics research group (from 1992)", "1992", "", "former", "verified", "https://rodneybrooks.com/predictions-scorecard-2026-january-01/"),
    ("P_BROOKS", "O_RETHINK", "Founder", "2008", "", "former", "verified", "https://rodneybrooks.com/predictions-scorecard-2026-january-01/"),
    ("P_BROOKS", "O_ROBUSTAI", "Co-founder", "", "", "current", "verified", "https://rodneybrooks.com/predictions-scorecard-2026-january-01/"),
    ("P_LI_FF", "O_WORLDLABS", "Founder", "", "", "current", "verified", "https://www.worldlabs.ai/about"),
    ("P_PEARL", "O_UCLA", "Professor of Computer Science", "", "", "current", "verified", "http://ftp.cs.ucla.edu/pub/stat_ser/r481.pdf"),
    ("P_SHANAHAN", "O_IMPERIAL", "Professor of AI (now Emeritus)", "", "", "former", "verified", "https://www.doc.ic.ac.uk/~mpsha/"),
    ("P_SHANAHAN", "O_GOOGLE", "Principal Scientist, Google DeepMind", "", "", "current", "verified", "https://www.doc.ic.ac.uk/~mpsha/"),
    # -- C5 Critical and sociotechnical
    ("P_BENDER", "O_DAIR", "Faculty Affiliate (DAIR team page)", "", "", "concurrent", "verified", "https://dair-institute.org/team/emily-m-bender/"),
    ("P_BENDER", "O_UW", "Thomas L. and Margo G. Wyckoff Endowed Professor of Linguistics", "2003", "", "current", "verified", "https://faculty.washington.edu/ebender/"),
    ("P_GEBRU", "O_MSR", "Postdoctoral researcher, FATE group", "2017", "2018", "former", "memory", "https://en.wikipedia.org/wiki/Timnit_Gebru"),
    ("P_GEBRU", "O_GOOGLE", "Co-lead, Ethical AI team", "2018", "2020-12", "former", "verified", "https://dair-institute.org/team/timnit-gebru/"),
    ("P_GEBRU", "O_DAIR", "Founder and Executive Director", "2021-12", "", "current", "verified", "https://dair-institute.org/press-release/"),
    ("P_HANNA", "O_GOOGLE", "Research scientist, Ethical AI", "", "2022-02", "former", "verified", "https://www.engadget.com/alex-hanna-dylan-baker-dair-233014682.html"),
    ("P_HANNA", "O_BERKELEY", "Lecturer, School of Information", "", "", "concurrent", "verified", "https://datasociety.net/research-library/challenging-ai-hype-and-tech-industry-power/"),
    ("P_HANNA", "O_DAIR", "Director of Research", "2022-02", "", "current", "verified", "https://www.engadget.com/alex-hanna-dylan-baker-dair-233014682.html"),
    ("P_TORRES", "O_CWRU", "Postdoctoral scholar, Inamori International Center for Ethics and Excellence", "", "", "current", "verified", "https://www.xriskology.com/"),
    ("P_CRAWFORD", "O_AINOW", "Co-founder", "2017", "", "former", "verified", "https://katecrawford.net/about"),
    ("P_CRAWFORD", "O_USC", "Research Professor, USC Annenberg; needs new org O_USC", "", "", "concurrent", "verified", "https://katecrawford.net/about"),
    ("P_CRAWFORD", "O_MSR", "Senior Principal Researcher, MSR-NYC", "", "", "current", "verified", "https://katecrawford.net/about"),
    ("P_WHITTAKER", "O_GOOGLE", "Founder, Open Research Group; organised 2018 walkout", "", "2019", "former", "verified", "https://www.engadget.com/signal-hires-meredith-walker-as-president-092649184.html"),
    ("P_WHITTAKER", "O_AINOW", "Co-founder; Faculty Director", "2017", "2021", "former", "verified", "https://www.ftc.gov/news-events/news/press-releases/2021/11/ftc-chair-lina-m-khan-announces-new-appointments-agency-leadership-positions"),
    ("P_WHITTAKER", "O_FTC", "Senior Advisor on Artificial Intelligence to the Chair", "2021-11", "2022", "former", "verified", "https://www.ftc.gov/news-events/news/press-releases/2021/11/ftc-chair-lina-m-khan-announces-new-appointments-agency-leadership-positions"),
    ("P_WHITTAKER", "O_SIGNAL", "President", "2022-09", "", "current", "verified", "https://www.engadget.com/signal-hires-meredith-walker-as-president-092649184.html"),
    ("P_KAK", "O_MOZILLA", "Global Policy Advisor", "", "2019", "former", "verified", "https://www.ftc.gov/news-events/news/press-releases/2021/11/ftc-chair-lina-m-khan-announces-new-appointments-agency-leadership-positions"),
    ("P_KAK", "O_AINOW", "Director of Global Policy", "2019", "2021", "former", "verified", "https://www.ftc.gov/news-events/news/press-releases/2021/11/ftc-chair-lina-m-khan-announces-new-appointments-agency-leadership-positions"),
    ("P_KAK", "O_FTC", "Senior Advisor on Artificial Intelligence", "2021-11", "2022", "former", "verified", "https://www.ftc.gov/news-events/news/press-releases/2021/11/ftc-chair-lina-m-khan-announces-new-appointments-agency-leadership-positions"),
    ("P_KAK", "O_AINOW", "Executive Director, later Co-Executive Director", "2022", "", "current", "verified", "https://democrats-energycommerce.house.gov/sites/evo-subsites/democrats-energycommerce.house.gov/files/evo-media-document/amba-kak-testimony_idc-ai-hearing_2023.10.18.pdf"),
    ("P_MYERSWEST", "O_AINOW", "Research Scholar", "", "2021", "former", "verified", "https://www.ftc.gov/news-events/news/press-releases/2021/11/ftc-chair-lina-m-khan-announces-new-appointments-agency-leadership-positions"),
    ("P_MYERSWEST", "O_FTC", "Senior Advisor on Artificial Intelligence", "2021-11", "2022", "former", "verified", "https://www.ftc.gov/news-events/news/press-releases/2021/11/ftc-chair-lina-m-khan-announces-new-appointments-agency-leadership-positions"),
    ("P_MYERSWEST", "O_AINOW", "Managing Director, later Co-Executive Director", "", "", "current", "verified", "https://democrats-energycommerce.house.gov/sites/evo-subsites/democrats-energycommerce.house.gov/files/evo-media-document/amba-kak-testimony_idc-ai-hearing_2023.10.18.pdf"),
    ("P_KHLAAF", "O_OPENAI", "Safety systems engineer (contractor); led Codex hazard analysis", "2020", "2021", "former", "verified", "https://arxiv.org/pdf/2207.14157"),
    ("P_KHLAAF", "O_TRAILOFBITS", "Engineering Director, ML Assurance", "", "", "former", "verified", "https://time.com/author/heidy-khlaaf/"),
    ("P_KHLAAF", "O_AINOW", "Chief AI Scientist", "", "", "current", "verified", "https://time.com/collections/time100-ai-2025/7305862/heidy-khlaaf/"),
    ("P_RAJI", "O_GOOGLE", "Student Researcher, Google AI (Research Mentorship Program, paired with the Ethical AI team)", "2018-06", "2019-11", "former", "verified", "https://rajiinio.github.io/assets/pdf/raji_cv.pdf"),
    ("P_RAJI", "O_AINOW", "Technology Fellow", "2019-10", "2020-10", "former", "verified", "https://rajiinio.github.io/assets/pdf/raji_cv.pdf"),
    ("P_RAJI", "O_AJL", "Harms Research Fellow", "2020-10", "2021-09", "former", "verified", "https://rajiinio.github.io/assets/pdf/raji_cv.pdf"),
    ("P_RAJI", "O_MOZILLA", "Trustworthy AI Research Fellow (2021-2023); Founder, Open Source Audit Tooling (2022-2025)", "2021", "2025", "former", "verified", "https://rajiinio.github.io/assets/pdf/raji_cv.pdf"),
    ("P_RAJI", "O_BERKELEY", "PhD student in Computer Science (expected 2026)", "2021", "", "current", "verified", "https://rajiinio.github.io/assets/pdf/raji_cv.pdf"),
    ("P_HAO", "O_MITTR", "Senior AI editor", "", "", "former", "verified", "https://karendhao.com/about"),
    ("P_HAO", "O_WSJ", "Reporter (American and Chinese tech companies)", "", "", "former", "verified", "https://karendhao.com/about"),
    ("P_HAO", "O_AINOW", "Board member ('I sit on the board of AI Now')", "", "", "concurrent", "verified", "https://karendhao.com/about"),
    ("P_MARGMITCHELL", "O_MSR", "Researcher (research lead, Seeing AI)", "2013", "2016", "former", "memory", "https://en.wikipedia.org/wiki/Margaret_Mitchell_(scientist)"),
    ("P_MARGMITCHELL", "O_GOOGLE", "Senior research scientist; founded and co-led Ethical AI team", "2016-11", "2021-02", "former", "memory", "https://en.wikipedia.org/wiki/Margaret_Mitchell_(scientist)"),
    ("P_MARGMITCHELL", "O_HF", "Chief Ethics Scientist (title from memory; employer verified)", "2021", "", "current", "memory", "https://en.wikipedia.org/wiki/Margaret_Mitchell_(scientist)"),
    ("P_MARCUS_G", "O_ADA", "Director", "", "", "current", "verified", "https://www.adalovelaceinstitute.org/about/our-people/"),
    ("P_MEDOW", "O_DAIR", "Director of Operations", "", "", "current", "verified", "https://dair-institute.org/team/mike-medow/"),
    ("P_MICELI", "O_WEIZENBAUM", "Research Group Lead, Data, Algorithmic Systems and Ethics", "", "", "concurrent", "verified", "https://www.weizenbaum-institut.de/en/projects/data-workers-inquiry/"),
    ("P_MICELI", "O_DAIR", "Research Lead", "", "", "current", "verified", "https://dair-institute.org/team/milagros-miceli/"),
    ("P_BAKER", "O_GOOGLE", "Software engineer", "", "2022-02", "former", "verified", "https://www.engadget.com/alex-hanna-dylan-baker-dair-233014682.html"),
    ("P_BAKER", "O_DAIR", "Lead Research Engineer", "2022-02", "", "current", "verified", "https://dair-institute.org/team/"),
    ("P_LUCCIONI", "O_HF", "Researcher, AI and climate", "", "2026", "former", "verified", "https://arxiv.org/pdf/2311.16863"),
    ("P_LUCCIONI", "O_SUSTAINABLE_AI", "Co-Founder and Chief Scientific Officer", "2026", "", "current", "verified", "https://www.sashaluccioni.com/"),
    ("P_BIRHANE", "O_MOZILLA", "Fellow, trustworthy AI (affiliation on 2021 paper)", "", "", "former", "verified", "https://arxiv.org/pdf/2106.15590"),
    ("P_BIRHANE", "O_AIAL", "Founder and lead", "", "", "current", "verified", "https://aial.ie/"),
    ("P_BUOLAMWINI", "O_MIT", "Researcher, MIT Media Lab (Gender Shades)", "", "", "former", "verified", "https://proceedings.mlr.press/v81/buolamwini18a/buolamwini18a.pdf"),
    ("P_BUOLAMWINI", "O_AJL", "Founder and President", "", "", "current", "verified", "https://www.ajl.org/about"),
    ("P_GRAY", "O_MSR", "Senior Principal Researcher (nearly 15 years)", "", "", "former", "verified", "https://marylgray.org/bio/"),
    ("P_GRAY", "O_RESOLVE", "Principal Investigator", "", "", "current", "verified", "https://marylgray.org/bio/"),
    ("P_BENJAMIN", "O_PRINCETON", "Alexander Stewart 1886 Professor of African American Studies", "", "", "current", "verified", "https://www.ruhabenjamin.com/about"),
    ("P_NOBLE", "O_UCLA", "David O. Sears Presidential Endowed Chair of Social Sciences and Professor", "", "", "current", "verified", "https://safiyaunoble.com/bio-cv/"),
    ("P_GIVENS", "O_CDT", "President & CEO", "", "", "current", "verified", "https://democrats-edworkforce.house.gov/download/03/09/2026/witness-testimony-10?download=1"),
    # -- C6 Practitioners and independent observers
    ("P_DELANGUE", "O_HF", "CEO / co-founder", "2016", "", "current", "verified", "https://a16z.com/podcast/hugging-faces-ceo-on-open-source-ai-model-routing-and-the-future-of-competition/"),
    ("P_MOLLICK", "O_WHARTON", "Associate Professor of Management; Co-Director, Generative AI Labs", "", "", "current", "verified", "https://mgmt.wharton.upenn.edu/profile/emollick/"),
    ("P_KARPATHY", "O_OPENAI", "Research scientist, founding member", "2015", "2017", "former", "verified", "https://karpathy.ai/"),
    ("P_KARPATHY", "O_TESLA", "Director of AI (Autopilot computer vision)", "2017", "2022", "former", "verified", "https://karpathy.ai/"),
    ("P_KARPATHY", "O_OPENAI", "Returned; built team on midtraining and synthetic data generation", "2023", "2024-02", "former", "verified", "https://karpathy.ai/"),
    ("P_KARPATHY", "O_EUREKA", "Founder (AI-native education startup)", "2024", "", "former", "verified", "https://techcrunch.com/2024/07/16/after-tesla-and-openai-andrej-karpathys-startup-aims-to-apply-ai-assistants-to-education/"),
    ("P_KARPATHY", "O_ANTHROPIC", "Pre-training team (leads group using Claude to accelerate pre-training research)", "2026-05", "", "current", "verified", "https://techcrunch.com/2026/05/19/openai-co-founder-andrej-karpathy-joins-anthropics-pre-training-team/"),
    ("P_EVANS", "O_A16Z", "Partner", "2014", "", "former", "verified", "https://techcrunch.com/2020/05/19/benedict-evans-joins-ef/"),
    # -- C7 Frontier labs and builders
    ("P_ALTMAN", "O_OPENAI", "CEO", "", "", "current", "verified", "https://openai.com/our-structure/"),
    ("P_PACHOCKI", "O_OPENAI", "Researcher; Director of Research (GPT-4, OpenAI Five)", "2017", "2024-05", "former", "verified", "https://openai.com/index/jakub-pachocki-announced-as-chief-scientist/"),
    ("P_PACHOCKI", "O_OPENAI", "Chief Scientist", "2024-05", "", "current", "verified", "https://openai.com/index/jakub-pachocki-announced-as-chief-scientist/"),
    ("P_AMODEI", "O_GOOGLE", "Senior Research Scientist, Google Brain", "", "", "former", "verified", "https://www.darioamodei.com/"),
    ("P_AMODEI", "O_OPENAI", "VP of Research", "", "2020", "former", "verified", "https://openai.com/index/organizational-update/"),
    ("P_AMODEI", "O_ANTHROPIC", "CEO (co-founder)", "2021", "", "current", "verified", "https://www.darioamodei.com/essay/machines-of-loving-grace"),
    ("P_CLARK", "O_OPENAI", "Policy Director (earlier Strategy & Communications Director)", "", "", "former", "verified", "https://jack-clark.net/about/"),
    ("P_CLARK", "O_HAI", "Founding member, AI Index", "2017", "2024", "former", "verified", "https://jack-clark.net/about/"),
    ("P_CLARK", "O_ANTHROPIC", "Co-founder and Head of Policy", "2021", "", "current", "verified", "https://jack-clark.net/about/"),
    ("P_OLAH", "O_GOOGLE", "Researcher, Google Brain", "", "", "former", "verified", "https://colah.github.io/about.html"),
    ("P_OLAH", "O_OPENAI", "Led interpretability research", "", "", "former", "verified", "https://colah.github.io/about.html"),
    ("P_OLAH", "O_ANTHROPIC", "Co-founder", "2021", "", "current", "verified", "https://colah.github.io/about.html"),
    ("P_HASSABIS", "O_GOOGLE", "Co-founder and CEO, (Google) DeepMind", "2010", "", "current", "verified", "https://deepmind.google/about/"),
    ("P_LEGG", "O_GOOGLE", "Co-founder; Chief AGI Scientist, Google DeepMind", "2010", "", "current", "verified", "http://www.vetta.org/about-me/"),
    ("P_SULEYMAN", "O_GOOGLE", "Co-founder, DeepMind", "2010", "", "former", "verified", "http://www.vetta.org/about-me/"),
    ("P_SULEYMAN", "O_MICROSOFT", "Head of Microsoft AI; MAI Superintelligence Team lead", "2024", "", "current", "verified", "https://microsoft.ai/news/towards-humanist-superintelligence/"),
    ("P_ZUCKERBERG", "O_META_FAIR", "Founder, Chairman and CEO, Meta", "", "", "current", "verified", "https://www.meta.com/about/leadership/mark-zuckerberg/"),
    ("P_SUTSKEVER", "O_GOOGLE", "Research scientist, Google Brain", "", "", "former", "verified", "https://www.utoronto.ca/news/google-acquires-u-t-neural-networks-company"),
    ("P_SUTSKEVER", "O_OPENAI", "Co-founder; Chief Scientist", "2015", "2024-05", "former", "verified", "https://openai.com/index/jakub-pachocki-announced-as-chief-scientist/"),
    ("P_SUTSKEVER", "O_SSI", "Co-founder; CEO since 2025-07", "2024", "", "current", "verified", "https://ssi.inc/updates"),
    ("P_MUSK", "O_OPENAI", "Co-founder; board member", "2015", "2018", "former", "verified", "https://openai.com/index/introducing-openai/"),
    ("P_MUSK", "O_XAI", "Founder", "2023", "", "current", "verified", "https://fortune.com/2026/02/02/elon-musk-spacex-xai-ipo-trillion/"),
    ("P_MENSCH", "O_GOOGLE", "Researcher, DeepMind", "", "2023", "former", "verified", "https://londontechweek.com/speakers/arthur-mensch"),
    ("P_MENSCH", "O_MISTRAL", "Co-founder and CEO", "2023-04", "", "current", "verified", "https://mistral.ai/about"),
    ("P_SMITH_B", "O_MICROSOFT", "Vice Chair and President", "", "", "current", "verified", "https://blogs.microsoft.com/on-the-issues/2025/05/08/winning-the-ai-race/"),
    # -- C8 Existential-risk and pause advocates
    ("P_YUDKOWSKY", "O_MIRI", "Co-founder (founded as Singularity Institute for AI)", "2000", "", "current", "verified", "https://intelligence.org/about/"),
    ("P_SOARES", "O_MIRI", "President", "", "", "current", "verified", "https://intelligence.org/team/"),
    ("P_TEGMARK", "O_FLI", "Founder and Chair", "2014", "", "current", "verified", "https://futureoflife.org/about-us/our-history/"),
    ("P_AGUIRRE", "O_FLI", "Co-founder (board); Executive Director; now President and CEO", "2014", "", "current", "verified", "https://futureoflife.org/about-us/our-people/"),
    ("P_MIOTTI", "O_CONJECTURE", "Strategy and governance (title from memory)", "", "", "former", "verified", "https://arxiv.org/pdf/2310.20563v1"),
    ("P_MIOTTI", "O_CONTROLAI", "Founder & CEO", "", "", "current", "verified", "https://controlai.org/about"),
    ("P_LEAHY", "O_ELEUTHERAI", "Founder", "", "", "former", "verified", "https://controlai.org/about"),
    ("P_LEAHY", "O_CONJECTURE", "Founder", "", "", "former", "verified", "https://controlai.org/about"),
    ("P_LEAHY", "O_CONTROLAI", "US Executive Director", "", "", "current", "verified", "https://controlai.org/about"),
    ("P_ELMORE", "O_PAUSEAI_US", "Founder & Executive Director", "2024", "", "current", "verified", "https://www.pauseai-us.org/about/"),
    ("P_KRUEGER", "O_AISI", "Founding Research Director", "", "", "former", "verified", "https://futureoflife.org/wp-content/uploads/2026/07/AI-Safety-Index-Summer-2026-Digital-14-Jul.pdf"),
    ("P_KRUEGER", "O_EVITABLE", "Founder", "", "", "current", "verified", "https://evitable.com/"),
    ("P_RUSSELL", "O_CHAI", "Director", "2016", "", "current", "verified", "https://futureoflife.org/wp-content/uploads/2026/07/AI-Safety-Index-Summer-2026-Digital-14-Jul.pdf"),
    ("P_HINTON", "O_GOOGLE", "VP Engineering Fellow (half-time)", "2013", "2023", "former", "verified", "https://www.cs.toronto.edu/~hinton/briefbio23.txt"),
    ("P_HINTON", "O_UTORONTO", "Emeritus Professor of Computer Science", "", "", "current", "verified", "https://safe.ai/work/statement-on-ai-risk"),
    ("P_KLEINMAN", "O_FLI", "Head of US Policy", "", "", "current", "verified", "https://futureoflife.org/statement/head-of-us-policy-on-the-white-house-ai-legislative-recommendations/"),
    # -- C9 Accelerationists and techno-optimists
    ("P_HUANG", "O_SEQUOIA", "Partner (growth team; 'general partner' per MIT TR 2026)", "", "", "current", "verified", "https://sequoiacap.com/people/sonya-huang/"),
    ("P_ANDREESSEN", "O_A16Z", "Cofounder and general partner", "2009", "", "current", "verified", "https://a16z.com/author/marc-andreessen/"),
    ("P_HOROWITZ", "O_A16Z", "Cofounder and general partner", "2009", "", "current", "verified", "https://a16z.com/author/ben-horowitz/"),
    ("P_SACKS", "O_WHITEHOUSE", "White House AI & Crypto Czar (special government employee); then PCAST co-chair from March 2026 (advisory, not a staff post)", "2025", "2026-03", "former", "verified", "https://techcrunch.com/2026/03/26/david-sacks-is-done-as-ai-czar-heres-what-hes-doing-instead/"),
    ("P_SACKS", "O_CRAFT", "Co-founder and partner", "2017", "", "current", "verified", "https://www.craftventures.com/team/david-sacks"),
    ("P_VERDON", "O_GOOGLE", "Quantum machine learning (TensorFlow Quantum)", "", "", "former", "verified", "https://arxiv.org/pdf/2003.02989v1"),
    ("P_VERDON", "O_EXTROPIC", "Founder and CEO", "2022", "", "current", "verified", "https://extropic.ai/writing/extropic-announces-seed-round"),
    ("P_TAN", "O_YC", "Partner", "2011", "2015", "former", "verified", "https://www.ycombinator.com/people/garry-tan"),
    ("P_TAN", "O_YC", "President and CEO", "2023-01", "", "current", "verified", "https://www.ycombinator.com/people/garry-tan"),
    ("P_CASADO", "O_A16Z", "General partner, infrastructure", "2016", "", "current", "verified", "https://a16z.com/author/martin-casado/"),
    ("P_PERAULT", "O_ABUNDANCE", "Fellow of the Abundance Institute while heading a16z AI policy", "", "", "concurrent", "verified", "https://a16z.com/author/matt-perault/"),
    ("P_PERAULT", "O_A16Z", "Head of AI policy", "", "", "current", "verified", "https://a16z.com/author/matt-perault/"),
    ("P_THIERER", "O_RSTREET", "Resident senior fellow, technology and innovation", "2022", "", "former", "verified", "https://www.rstreet.org/people/adam-thierer/"),
    ("P_CHILSON", "O_ABUNDANCE", "Head of AI policy", "", "", "current", "verified", "https://abundance.institute/about"),
    ("P_BALL", "O_WHITEHOUSE", "Senior policy advisor for AI and emerging technology, OSTP", "2025", "2025", "former", "verified", "https://www.thefai.org/profile/dean-ball"),
    ("P_BALL", "O_FAI", "Senior fellow (now non-resident senior fellow)", "2025", "2026", "former", "verified", "https://www.thefai.org/profile/dean-ball"),
    ("P_BALL", "O_OPENAI", "Head of strategic futures", "2026", "", "current", "verified", "https://www.thefai.org/profile/dean-ball"),
    ("P_KHOSLA", "O_KHOSLA", "Founder", "2004", "", "current", "verified", "https://www.khoslaventures.com/team/vinod-khosla"),
    ("P_HUANG_J", "O_NVIDIA", "Founder, President and CEO", "1993", "", "current", "verified", "https://www.nvidia.com/en-us/about-nvidia/board-of-directors/jensen-huang/"),
    # -- C10 National-security and geopolitical strategists
    ("P_ASCHENBRENNER", "O_OPENAI", "Researcher (Superalignment team: memory; Fortune says researcher)", "2023", "2024", "former", "verified", "https://fortune.com/2026/03/05/leopold-aschenbrenner-ai-hedge-fund-superintelligence-agi-power-companies-crypto-miners/"),
    ("P_ASCHENBRENNER", "O_SALP", "Founder", "2024", "", "current", "verified", "https://fortune.com/2026/03/05/leopold-aschenbrenner-ai-hedge-fund-superintelligence-agi-power-companies-crypto-miners/"),
    ("P_SCHMIDT", "O_GOOGLE", "CEO and Chairman (Google)", "2001", "2011", "former", "verified", "https://www.scsp.ai/about/who-we-are/"),
    ("P_SCHMIDT", "O_NSCAI", "Chair", "2018", "2021", "former", "verified", "https://cybercemetery.unt.edu/nscai/20211005231038mp_/https:/www.nscai.gov/wp-content/uploads/2021/03/Full-Report-Digital-1.pdf"),
    ("P_SCHMIDT", "O_SCSP", "Founder; Chair", "2021", "", "current", "verified", "https://www.scsp.ai/about/who-we-are/"),
    ("P_BAJRAKTARI", "O_NSCAI", "Executive Director", "", "2021", "former", "verified", "https://www.scsp.ai/about/who-we-are/"),
    ("P_BAJRAKTARI", "O_SCSP", "President and CEO", "2021", "", "current", "verified", "https://www.scsp.ai/about/who-we-are/"),
    ("P_MATHENY", "O_NSCAI", "Commissioner (appointed by Congress)", "2018", "", "former", "verified", "https://www.rand.org/about/people/m/matheny_jason.html"),
    ("P_MATHENY", "O_CSET", "Founding Director", "2019", "2021", "former", "verified", "https://www.rand.org/about/people/m/matheny_jason.html"),
    ("P_MATHENY", "O_WHITEHOUSE", "Technology and national security policy lead (NSC and OSTP)", "2021", "2022-07", "former", "verified", "https://www.rand.org/about/people/m/matheny_jason.html"),
    ("P_MATHENY", "O_RAND", "President and CEO", "2022-07", "", "current", "verified", "https://www.rand.org/about/people/m/matheny_jason.html"),
    ("P_MITRE", "O_DOD", "Senior advisor to the deputy secretary for data and AI; executive director, 2018 National Defense Strategy", "", "", "former", "verified", "https://www.rand.org/about/people/m/mitre_jim.html"),
    ("P_MITRE", "O_RAND", "Senior Vice President and Chief Research Officer (earlier: VP and director, Global and Emerging Risks)", "", "", "current", "verified", "https://www.rand.org/about/people/m/mitre_jim.html"),
    ("P_TONER", "O_OPENPHIL", "Senior Research Analyst", "", "", "former", "verified", "https://cset.georgetown.edu/staff/helen-toner/"),
    ("P_TONER", "O_OPENAI", "Board member", "2021", "2023", "former", "verified", "https://cset.georgetown.edu/wp-content/uploads/Senate-Judiciary-written-testimony-2026-04-22-Toner.pdf"),
    ("P_TONER", "O_CSET", "Executive Director (earlier Director of Strategy and Foundational Research Grants)", "2019", "", "current", "verified", "https://cset.georgetown.edu/staff/helen-toner/"),
    ("P_SCHARRE", "O_DOD", "Office of the Secretary of Defense (autonomy and emerging weapons policy)", "", "", "former", "verified", "https://www.cnas.org/people/paul-scharre"),
    ("P_SCHARRE", "O_CNAS", "Executive Vice President", "", "", "current", "verified", "https://www.cnas.org/people/paul-scharre"),
    ("P_FIST", "O_CNAS", "Fellow (now Adjunct Senior Fellow)", "", "", "former", "verified", "https://ifp.org/author/tim-fist/"),
    ("P_FIST", "O_IFP", "President", "", "", "current", "verified", "https://ifp.org/author/tim-fist/"),
    ("P_KRATSIOS", "O_WHITEHOUSE", "Chief Technology Officer of the United States", "2019", "2021", "former", "verified", "https://www.whitehouse.gov/ostp/michael-kratsios/"),
    ("P_KRATSIOS", "O_DOD", "Acting Under Secretary of Defense for Research and Engineering", "2020-07", "2021", "former", "verified", "https://www.aip.org/fyi/2020/kratsios-steps-after-griffin-resigns-pentagon-rd-head"),
    ("P_KRATSIOS", "O_SCALE_AI", "Managing Director", "2021", "2025", "former", "memory", ""),
    ("P_KRATSIOS", "O_WHITEHOUSE", "Director, OSTP; Assistant to the President for Science and Technology", "2025", "", "current", "verified", "https://www.whitehouse.gov/ostp/michael-kratsios/"),
    ("P_BUCHANAN", "O_CSET", "Senior Faculty Fellow; Director, CyberAI Project", "", "2021", "former", "verified", "https://cset.georgetown.edu/staff/ben-buchanan/"),
    ("P_BUCHANAN", "O_WHITEHOUSE", "Director for Technology and National Security, National Security Council; then White House Special Advisor for AI", "2021", "2025-01", "former", "verified", "https://cyber.harvard.edu/people/ben-buchanan"),
    ("P_BUCHANAN", "O_JHU", "Dmitri Alperovitch Assistant Professor, Johns Hopkins School of Advanced International Studies (SAIS)", "2025", "", "current", "verified", "https://cyber.harvard.edu/people/ben-buchanan"),
    ("P_DING", "O_HAI", "Postdoctoral / predoctoral fellow (CISAC, joint with HAI)", "2020", "2022", "former", "verified", "https://jeffreyjding.github.io/documents/Curriculum%20Vitae%20Jeffrey%20Ding%20May%202026.pdf"),
    ("P_LUCKEY", "O_ANDURIL", "Founder", "", "", "current", "verified", "https://www.cbsnews.com/news/palmer-luckey-ai-powered-autonomous-weapons-future-of-warfare-60-minutes-transcript/"),
    ("P_SCHIMPF", "O_ANDURIL", "Co-founder and CEO", "", "", "current", "verified", "https://www.anduril.com/news/anduril-partners-with-openai-to-advance-u-s-artificial-intelligence-leadership-and-protect-u-s"),
    ("P_KARP", "O_PALANTIR", "Co-founder and CEO", "", "", "current", "verified", "https://www.penguinrandomhouse.com/books/760945/the-technological-republic-by-alexander-c-karp-and-nicholas-w-zamiska/"),
    ("P_ZAMISKA", "O_PALANTIR", "Head of corporate affairs and legal counsel to the office of the CEO", "", "", "current", "verified", "https://www.penguinrandomhouse.com/books/760945/the-technological-republic-by-alexander-c-karp-and-nicholas-w-zamiska/"),
    ("P_WANG", "O_SCALE_AI", "Co-founder and CEO", "", "2025", "former", "verified", "https://techcrunch.com/2025/06/13/scale-ai-confirms-significant-investment-from-meta-says-ceo-alexandr-wang-is-leaving/"),
    ("P_WANG", "O_META_FAIR", "Superintelligence efforts (Chief AI Officer per later press, memory)", "2025", "", "current", "verified", "https://techcrunch.com/2025/06/13/scale-ai-confirms-significant-investment-from-meta-says-ceo-alexandr-wang-is-leaving/"),
    # -- C11 Governance, regulators and standards bodies
    ("P_SIOLI", "O_EU_AIOFFICE", "Director", "2024", "", "current", "verified", "https://digital-strategy.ec.europa.eu/en/news/ai-office-host-2-sessions-india-ai-impact-summit-2026"),
    ("P_SCHAAKE", "O_HAI", "Fellow (also non-resident fellow, Cyber Policy Center)", "", "", "current", "verified", "https://cyber.fsi.stanford.edu/people/marietje-schaake"),
    ("P_ANDERLJUNG", "O_GOVAI", "Principal Researcher", "", "", "current", "verified", "https://www.governance.ai/team"),
    ("P_GARFINKEL", "O_OXFORD_AIGI", "Postdoctoral researcher on AIGI core team", "", "", "concurrent", "verified", "https://www.oxfordmartin.ox.ac.uk/ai-governance"),
    ("P_GARFINKEL", "O_GOVAI", "Director / Executive Director", "2021", "", "current", "verified", "https://www.governance.ai/about-us"),
    ("P_TRAGER", "O_GOVAI", "International Governance Lead", "", "", "concurrent", "verified", "https://www.governance.ai/team"),
    ("P_TRAGER", "O_OXFORD_AIGI", "Director", "", "", "current", "verified", "https://www.oxfordmartin.ox.ac.uk/ai-governance"),
    ("P_HADFIELD", "O_OPENAI", "Affiliation listed on 2023 paper (policy adviser, memory)", "", "", "former", "verified", "https://arxiv.org/pdf/2307.03718"),
    ("P_HADFIELD", "O_JHU", "Bloomberg Distinguished Professor of AI Alignment and Governance", "", "", "current", "verified", "https://www.cs.jhu.edu/faculty/gillian-hadfield/"),
    ("P_WIENER", "O_CALIFORNIA", "State Senator, District 11", "2016", "", "current", "verified", "https://sd11.senate.ca.gov/biography"),
    ("P_BORES", "O_NEWYORK", "Assemblymember, District 73", "", "", "current", "verified", "https://nyassembly.gov/mem/Alex-Bores/bio/"),
    ("P_BOMMASANI", "O_HAI", "Senior Research Scholar", "", "", "current", "verified", "https://hai.stanford.edu/people/rishi-bommasani"),
    ("P_CUELLAR", "O_CALIFORNIA", "Associate Justice, Supreme Court of California", "2015-01", "2021-10", "former", "verified", "https://supreme.courts.ca.gov/associate-justice-mariano-florentino-cuellar"),
    ("P_CUELLAR", "O_CARNEGIE", "President", "2021-11", "2026-06", "former", "verified", "https://carnegieendowment.org/people/mariano-florentino-tino-cuellar"),
    ("P_CUELLAR", "O_HAI", "Senior Fellow; Cameron Schrier Family Professor, Stanford Law School", "", "", "concurrent", "verified", "https://www.anthropic.com/news/tino-cuellar"),
    ("P_CUELLAR", "O_ANTHROPIC", "Chief Global Affairs Officer", "2026-08", "", "current", "verified", "https://www.anthropic.com/news/tino-cuellar"),
    ("P_GILL", "O_UN", "Under-Secretary-General; Special Envoy for Digital and Emerging Technologies", "", "", "current", "verified", "https://www.un.org/independent-international-scientific-panel-ai/sites/default/files/2026-11/transition_announcement_11232026.pdf"),
    ("P_PERLMUTTER", "O_USCO", "Register of Copyrights (removal in May 2025 contested in court)", "2020", "", "current", "verified", "https://www.copyright.gov/about/leadership/shira-perlmutter.html"),
    ("P_RANI", "O_ILO", "Senior Economist", "", "", "current", "verified", "https://www.ilo.org/resource/article/artificial-intelligence-illusion-how-invisible-workers-fuel-automated"),
    ("P_ELENANY", "O_UNESCO", "Director-General", "2025", "", "current", "verified", "https://www.unesco.org/en/director-general"),
    ("P_REVANUR", "O_ENCODE", "Founder & President", "2020-07", "", "current", "verified", "https://encodeai.org/person/sneha-revanur/"),
    ("P_GANDHI", "O_ENCODE", "Co-Executive Director", "", "", "current", "verified", "https://encodeai.org/person/sunny-gandhi/"),
    ("P_CALVIN", "O_CAIS", "Center for AI Safety Action Fund (CAIS's advocacy affiliate)", "", "", "former", "verified", "https://encodeai.org/person/nathan-calvin/"),
    ("P_CALVIN", "O_ENCODE", "Chief Strategy Officer (earlier General Counsel)", "", "", "current", "verified", "https://encodeai.org/person/nathan-calvin/"),
    ("P_AMADAE", "O_CSER", "Director", "2025-03", "", "current", "verified", "https://www.cser.ac.uk/team/s-m-amadae/"),
    ("P_AVIN", "O_CSER", "Assistant Research Professor (earlier Senior Research Associate)", "", "", "current", "verified", "https://www.cser.ac.uk/team/shahar-avin/"),
    ("P_HEIDE", "O_SAIF", "Executive Director", "", "", "current", "verified", "https://saif.org/about-and-contact/"),
    ("P_THOMSON", "O_SAIF", "Deputy Director", "", "", "current", "verified", "https://saif.org/about-and-contact/"),
    # -- C12 Chinese AI ecosystem
    ("P_LIANG", "O_DEEPSEEK", "Founder and CEO", "2023", "", "current", "memory", "https://en.wikipedia.org/wiki/DeepSeek"),
    ("P_YAO", "O_TSINGHUA", "Dean, IIIS and College of AI", "", "", "current", "verified", "https://idais.ai/dialogue/idais-shanghai/"),
    ("P_XUE", "O_TSINGHUA", "Dean, Schwarzman College; Director, I-AIIG", "", "", "current", "verified", "https://idais.ai/dialogue/idais-shanghai/"),
    ("P_ZHANG_Y", "O_MSR", "Managing Director, Microsoft Research Asia", "", "", "former", "verified", "https://air.tsinghua.edu.cn/en/info/1044/1172.htm"),
    ("P_ZHANG_Y", "O_TSINGHUA", "Chair Professor; Dean, Institute for AI Industry Research (AIR)", "", "", "current", "verified", "https://idais.ai/dialogue/idais-shanghai/"),
    ("P_FU", "O_PRC_STATECOUNCIL", "Vice Minister of Foreign Affairs", "", "", "former", "verified", "https://ciss.tsinghua.edu.cn/info/banner/7906"),
    ("P_FU", "O_TSINGHUA", "Chair, Center for International Security and Strategy (CISS)", "", "", "current", "memory", "https://ciss.tsinghua.edu.cn/info/banner/7906"),
    ("P_ZENG", "O_IDAIS", "Signed IDAIS-Beijing and IDAIS-Venice", "", "", "concurrent", "verified", "https://idais.ai/dialogue/idais-venice/"),
    ("P_ZENG", "O_BJ_AISG", "Founding Dean", "2024", "", "current", "verified", "https://beijing-aisi.ac.cn/"),
    ("P_TSE", "O_CONCORDIA", "Founder and CEO", "2020", "", "current", "verified", "https://concordia-ai.com/about-us/faqs/"),
    ("P_ZHOU_B", "O_IDAIS", "Attended Shanghai 2025 and London 2026; not on the signatory lists", "", "", "concurrent", "verified", "https://idais.ai/dialogues/"),
    ("P_ZHOU_B", "O_SHLAB", "Director", "", "", "current", "verified", "https://idais.ai/dialogues/"),
    ("P_ZHANG_P", "O_IDAIS", "Signed IDAIS-Beijing red-lines statement (2024)", "", "", "concurrent", "verified", "https://idais.ai/dialogue/idais-beijing/"),
    ("P_ZHANG_P", "O_ZHIPU", "CEO", "", "", "current", "verified", "https://idais.ai/dialogue/idais-beijing/"),
    ("P_TANG_J", "O_IDAIS", "Signed IDAIS-Venice statement (2024)", "", "", "concurrent", "verified", "https://idais.ai/dialogue/idais-venice/"),
    ("P_TANG_J", "O_ZHIPU", "Chief Scientist", "", "", "current", "verified", "https://idais.ai/dialogue/idais-venice/"),
    ("P_YANG_Z", "O_MOONSHOT", "CEO", "2023", "", "current", "verified", "https://aisafetychina.com/assets/State-of-AI-Safety-in-China-2026.pdf"),
    ("P_WU_E", "O_ALIBABA", "CEO, Alibaba Group", "", "", "current", "verified", "https://www.alibabacloud.com/blog/aliviews-eddie-wu-shares-alibabas-strategic-full-stack-ai-roadmap-at-the-2026-apsara-conference_603595"),
    ("P_REN", "O_HUAWEI", "CEO (founder)", "", "", "current", "verified", "http://paper.people.com.cn/rmrb/pc/content/202506/10/content_30078133.html"),
    ("P_HUANG_T", "O_BAAI", "Chairman (as listed March 2024; also Professor, School of Computer Science, Peking University)", "", "", "current", "verified", "https://idais.ai/dialogue/idais-beijing/"),
    ("P_WANG_Z", "O_BAAI", "Director (as listed March 2024)", "", "", "current", "verified", "https://idais.ai/dialogue/idais-beijing/"),
    # -- C13 Transformative-growth economists
    ("P_KORINEK", "O_UVA", "Professor of Economics and Darden; Faculty Director, EconTAI", "", "", "current", "verified", "https://www.korinek.com/"),
    ("P_JONES_C", "O_BERKELEY", "Associate Professor and Professor, Department of Economics", "2001", "2008", "former", "verified", "https://www.gsb.stanford.edu/faculty-research/faculty/chad-jones"),
    ("P_JONES_C", "O_ANTHROPIC", "On leave from Stanford GSB at Anthropic since 30 June 2026", "2026", "", "concurrent", "verified", "https://web.stanford.edu/~chadj/cv.html"),
    ("P_JONES_C", "O_STANFORD_GSB", "STANCO 25 Professor of Economics (on leave at Anthropic from 30 June 2026)", "2009-04", "", "current", "verified", "https://web.stanford.edu/~chadj/cv.html"),
    ("P_DAVIDSON", "O_OPENPHIL", "Researcher; author of the 2021 explosive-growth report", "", "", "former", "verified", "https://www.lesswrong.com/posts/dGWMCFkETTg8EZ2bB/could-advanced-ai-drive-explosive-economic-growth"),
    ("P_DAVIDSON", "O_FORETHOUGHT", "Researcher", "", "", "current", "verified", "https://www.econtai.org/research/AutomatingAIResearch.pdf"),
    ("P_TRAMMELL", "O_SDEL", "Economist", "", "", "current", "verified", "https://philiptrammell.com/"),
    ("P_ERDIL", "O_EPOCH", "Researcher", "", "2025", "former", "verified", "https://arxiv.org/pdf/2309.11690"),
    ("P_ERDIL", "O_MECHANIZE", "Co-founder", "2025-04", "", "current", "verified", "https://www.mechanize.work/announcing-mechanize-inc"),
    ("P_BESIROGLU", "O_MIT", "MIT FutureTech (affiliation on arXiv 2309.11690v3)", "", "", "former", "verified", "https://arxiv.org/pdf/2309.11690"),
    ("P_BESIROGLU", "O_EPOCH", "Researcher", "", "2025", "former", "verified", "https://arxiv.org/pdf/2309.11690"),
    ("P_BESIROGLU", "O_MECHANIZE", "Co-founder", "2025-04", "", "current", "verified", "https://www.mechanize.work/announcing-mechanize-inc"),
    ("P_BARNETT", "O_MECHANIZE", "Co-founder", "2025-04", "", "current", "verified", "https://www.mechanize.work/announcing-mechanize-inc"),
    ("P_HALPERIN", "O_UVA", "Economist", "", "", "current", "verified", "https://www.econtai.org/research/AutomatingAIResearch.pdf"),
    ("P_MACASKILL", "O_FORETHOUGHT", "President and Senior Research Fellow", "", "", "current", "verified", "https://www.forethought.org/people/william-macaskill"),
    ("P_TONETTI", "O_STANFORD_GSB", "Economist", "", "", "current", "verified", "https://web.stanford.edu/~chadj/JonesTonetti_Automation.pdf"),
    # -- C14 AI welfare and moral status
    ("P_LONG", "O_NYU", "PhD in Philosophy", "", "", "former", "verified", "https://eleosai.org/about/"),
    ("P_LONG", "O_ELEOS", "Executive Director", "", "", "current", "verified", "https://eleosai.org/about/"),
    ("P_SEBO", "O_NYU_CMEP", "Director (also Associate Professor of Environmental Studies, NYU)", "2022", "", "current", "verified", "https://nonhumanminds.org/about/"),
    ("P_BUTLIN", "O_ELEOS", "Senior Research Lead", "", "", "current", "verified", "https://eleosai.org/about/"),
    ("P_BIRCH", "O_LSE", "Philosopher; launched Jeremy Coller Centre for Animal Sentience (Sept 2025)", "", "", "current", "verified", "https://nonhumanminds.org/wp-content/uploads/2026/01/2025-CMEP-Annual-Report.pdf"),
    ("P_CHALMERS", "O_NYU", "University Professor of Philosophy and Neural Science", "", "", "current", "verified", "https://nonhumanminds.org/about/"),
    ("P_FISH", "O_ELEOS", "Researcher", "", "2024", "former", "verified", "https://arxiv.org/pdf/2411.00986"),
    ("P_FISH", "O_ANTHROPIC", "AI welfare researcher (first full-time hire)", "2024", "", "current", "verified", "https://nonhumanminds.org/wp-content/uploads/2026/01/2024-CMEP-Annual-Report-1.pdf"),
    ("P_CAMPBELL", "O_BERKELEY", "Assistant Director, Center for Human-Compatible AI", "", "", "former", "verified", "https://eleosai.org/about/"),
    ("P_CAMPBELL", "O_OPENAI", "Frontier AI policy / governance", "", "", "former", "verified", "https://eleosai.org/about/"),
    ("P_CAMPBELL", "O_ELEOS", "Managing Director", "", "", "current", "verified", "https://eleosai.org/about/"),
    ("P_CLATTERBUCK", "O_RETHINK_PRIORITIES", "Senior Research Manager, Worldview Investigations", "", "", "current", "verified", "https://rethinkpriorities.org/about-us/"),
    # -- C15 Creators, rights-holders and organized labor
    ("P_RASENBERGER", "O_AUTHORSGUILD", "Chief Executive Officer", "", "", "current", "verified", "https://authorsguild.org/about/staff/"),
    ("P_NEWTONREX", "O_STABILITY", "VP Audio", "", "2023", "former", "verified", "https://thenextweb.com/news/generative-ai-exec-resigns-over-copyright-controversy"),
    ("P_NEWTONREX", "O_FAIRLYTRAINED", "CEO", "2024", "", "current", "verified", "https://www.fairlytrained.org/about"),
    ("P_CRABTREEIRELAND", "O_SAGAFTRA", "National Executive Director and Chief Negotiator", "", "", "current", "verified", "https://au.variety.com/2026/film/news/sag-aftra-ratification-ai-pension-merger-37340/"),
    ("P_ASTIN", "O_SAGAFTRA", "President", "2025", "", "current", "verified", "https://au.variety.com/2026/film/news/sag-aftra-ratification-ai-pension-merger-37340/"),
    ("P_SHULER", "O_AFLCIO", "President", "2021", "", "current", "verified", "https://www.wfae.org/2026-06-10/union-organizing-midterms-take-center-stage-at-afl-cio-convention-in-minneapolis"),
    ("P_COFFEY", "O_NMA", "President & CEO", "", "", "current", "verified", "https://www.newsmediaalliance.org/about-us/staff-directory/"),
    ("P_HOLZMUELLER", "O_GEMA", "CEO", "", "", "current", "verified", "https://www.gema.de/en/w/gema-prevails-over-suno"),
    ("P_WELP", "O_GEMA", "General Counsel", "", "", "current", "verified", "https://www.gema.de/en/w/gema-prevails-over-suno"),
    ("P_GLAZIER", "O_RIAA", "Chairman and CEO", "", "", "current", "verified", "https://www.riaa.com/news/record-companies-bring-landmark-cases-for-responsible-ai-againstsuno-and-udio-in-boston-and-new-york-federal-courts-respectively/"),
    # -- C16 Global majority and AI for development
    ("P_ABOUZEID", "O_AU", "Commissioner for Infrastructure and Energy, AU Commission", "", "", "former", "memory", "https://au.int/sites/default/files/documents/44004-doc-EN-_Continental_AI_Strategy_July_2024.pdf"),
    ("P_RAVINDRAN", "O_IITM", "Professor", "", "", "current", "verified", "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc2025115685601.pdf"),
    ("P_SINGH_A", "O_MEITY", "Additional Secretary (as of Nov 2025)", "", "", "current", "verified", "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc2025115685601.pdf"),
    ("P_NEKOTO", "O_MASAKHANE", "Leadership team, Masakhane Research Foundation", "", "", "current", "verified", "https://drive.google.com/uc?id=1175NtWO1Gs2Sk2FbcgbDO7Of2BT1GueF&export=download"),
    ("P_ABBOTT", "O_MASAKHANE", "Board member, Masakhane Research Foundation", "", "", "concurrent", "verified", "https://drive.google.com/uc?id=1175NtWO1Gs2Sk2FbcgbDO7Of2BT1GueF&export=download"),
    ("P_ABBOTT", "O_LELAPA", "CTO", "", "", "current", "verified", "https://lelapa.ai/team"),
    ("P_SIMINYU", "O_MASAKHANE", "Board member, Masakhane Research Foundation", "", "", "concurrent", "verified", "https://drive.google.com/uc?id=1175NtWO1Gs2Sk2FbcgbDO7Of2BT1GueF&export=download"),
    ("P_SIMINYU", "O_INDABA", "Trustee, Board of Trustees", "", "", "concurrent", "verified", "https://deeplearningindaba.com/wp-content/uploads/2025/04/Impact-Report-Deep-Learning-Indaba-2024-03.pdf"),
    ("P_SIMINYU", "O_DAIR", "Researcher", "", "", "current", "verified", "https://www.dair-institute.org/team/"),
    ("P_ADELANI", "O_MASAKHANE", "Board member, Masakhane Research Foundation", "", "", "concurrent", "verified", "https://drive.google.com/uc?id=1175NtWO1Gs2Sk2FbcgbDO7Of2BT1GueF&export=download"),
    ("P_ADELANI", "O_MILA", "Researcher (McGill University and Mila)", "", "", "current", "verified", "https://drive.google.com/uc?id=1175NtWO1Gs2Sk2FbcgbDO7Of2BT1GueF&export=download"),
    ("P_MARIVATE", "O_INDABA", "Trustee, Board of Trustees", "", "", "concurrent", "verified", "https://deeplearningindaba.com/wp-content/uploads/2025/04/Impact-Report-Deep-Learning-Indaba-2024-03.pdf"),
    ("P_MARIVATE", "O_LELAPA", "CIO", "", "", "current", "verified", "https://lelapa.ai/team"),
    ("P_CHAIR", "O_MASAKHANE", "Director, Masakhane African Languages Hub", "", "", "current", "verified", "https://itweb.africa/article/masakhane-initiative-to-tackle-africas-digital-language-gap/mQwkoq6YlnBM3r9A"),
    ("P_MOHAMED_S", "O_INDABA", "Co-founder and Chair of the Board of Trustees", "", "", "concurrent", "verified", "https://www.shakirm.com/"),
    ("P_MOHAMED_S", "O_GOOGLE", "Director for research, Google DeepMind", "2013", "", "current", "verified", "https://www.shakirm.com/"),
    ("P_CHETTY", "O_RIA", "Executive Director", "", "", "current", "verified", "https://researchictafrica.net/about/people/"),
    ("P_IJASAN", "O_RIA", "Research Director", "", "", "current", "verified", "https://researchictafrica.net/about/people/"),
    ("P_TIMCKE", "O_RIA", "Senior Research Associate", "", "", "current", "verified", "https://researchictafrica.net/wp-content/uploads/2025/08/Submission_UN-OSET-Tech-Envoy_RIA_2025.pdf"),
    ("P_CHOPRA", "O_KARYA", "Co-founder and CEO", "", "", "current", "verified", "https://skoll.org/attendee/manu-chopra"),
    ("P_MOILOA", "O_LELAPA", "CEO", "", "", "current", "verified", "https://lelapa.ai/team"),
    ("P_ADAMS_R", "O_GCAIG", "Founder and CEO", "", "", "current", "verified", "https://www.globalcenter.ai/about"),
    ("P_KABOGO", "O_KENYA_MICDE", "Cabinet Secretary (as of Mar 2025)", "", "", "current", "verified", "https://ict.go.ke/sites/default/files/2025-03/Kenya%20AI%20Strategy%202025%20-%202030.pdf"),
    ("P_KONE", "O_SMARTAFRICA", "Director General and CEO", "", "", "current", "verified", "https://smartafrica.org/smart-africa-and-digital-impact-alliance-launch-the-ai-leaders-collective-to-turn-africas-ai-priorities-into-action/"),
    # -- C17 Faith and humanist institutions
    ("P_HARRIS", "O_GOOGLE", "Design Ethicist", "", "", "former", "verified", "https://www.humanetech.com/impact-and-story"),
    ("P_HARRIS", "O_CHT", "Co-founder", "2018", "", "current", "verified", "https://www.humanetech.com/impact-and-story"),
    ("P_LEOXIV", "O_VATICAN", "Pope", "2025", "", "current", "verified", "https://www.vatican.va/content/leo-xiv/en/speeches/2025/may/documents/20250510-collegio-cardinalizio.html"),
    ("P_KIM_W", "O_NAE", "President", "", "", "current", "verified", "https://www.nae.org/wp-content/uploads/2025/06/Logos-Sofia-AI-Moratorium-Letter-6.23.pdf"),
    ("P_FERNANDEZ_VM", "O_VATICAN", "Prefect, Dicastery for the Doctrine of the Faith (as of Jan 2025)", "", "", "current", "verified", "https://www.vatican.va/roman_curia/congregations/cfaith/documents/rc_ddf_doc_20250128_antiqua-et-nova_en.html"),
    ("P_TOLENTINO", "O_VATICAN", "Prefect, Dicastery for Culture and Education (as of Jan 2025)", "", "", "current", "verified", "https://www.vatican.va/roman_curia/congregations/cfaith/documents/rc_ddf_doc_20250128_antiqua-et-nova_en.html"),
    ("P_PAGLIA", "O_RENAISSANCE", "President, Pontifical Academy for Life", "", "", "former", "verified", "https://www.romecall.org/wp-content/uploads/2022/03/RomeCall_Paper_web.pdf"),
    ("P_PEGORARO", "O_RENAISSANCE", "President, Pontifical Academy for Life", "", "", "current", "verified", "https://www.romecall.org/pontifical-academy-for-life-and-abu-dhabi-forum-for-peace-a-new-partnership-on-ai-ethics/"),
    ("P_BENANTI", "O_RENAISSANCE", "Scientific Director, RenAIssance Foundation", "", "", "current", "verified", "https://www.romecall.org/paolo-benanti-to-join-unesco-roundtable-on-plural-intelligences-and-agentic-ai/"),
    ("P_RASKIN", "O_MOZILLA", "Staff (role not stated)", "", "", "former", "verified", "https://www.datocms-assets.com/160835/1777905205-cht_report_theairoadmap.pdf"),
    ("P_RASKIN", "O_CHT", "Co-Founder", "2018", "", "current", "verified", "https://www.humanetech.com/team"),
    ("P_CARLTON", "O_CHT", "Senior Director of Strategy & Impact", "", "", "former", "verified", "https://www.datocms-assets.com/160835/1777905205-cht_report_theairoadmap.pdf"),
    # -- no camp
    ("P_HUANG_S", "O_GOOGLE", "Research engineer, DeepMind", "", "", "former", "verified", "https://saffronhuang.com/"),
    ("P_HUANG_S", "O_AISI", "Founding team; helped start the Societal Impacts team", "", "", "former", "verified", "https://saffronhuang.com/"),
    ("P_HUANG_S", "O_ANTHROPIC", "Research scientist, Societal Impacts team", "", "", "current", "verified", "https://saffronhuang.com/"),
    ("P_TALLINN", "O_CAIS", "Board member of CAIS", "", "", "concurrent", "verified", "https://futureoflife.org/person/jaan-tallinn/"),
    ("P_TALLINN", "O_CSER", "Co-founder; Member of CSER Advisory Board (insert before his FLI row: chronologically first)", "2012", "", "concurrent", "verified", "https://www.cser.ac.uk/people/team/"),
    ("P_TALLINN", "O_FLI", "Co-founder; Member of Board of Directors", "2014", "", "current", "verified", "https://futureoflife.org/person/jaan-tallinn/"),
    ("P_SETH", "O_SUSSEX", "Sussex Centre for Consciousness Science", "", "", "current", "verified", "https://ndownloader.figshare.com/files/53176463"),
    ("P_CRITCH", "O_MIRI", "Research Fellow", "", "", "former", "verified", "https://survivalandflourishing.fund/"),
    ("P_CRITCH", "O_CHAI", "Research scientist (full-time); retains a part-time appointment", "", "", "concurrent", "verified", "https://survivalandflourishing.fund/"),
    ("P_CRITCH", "O_SFF", "Founder (established SFF with Jaan Tallinn's support); SFF Advisor", "2019", "", "concurrent", "verified", "https://survivalandflourishing.fund/"),
    ("P_CRITCH", "O_HEALTHCAREAGENTS", "CEO and Co-founder", "", "", "current", "verified", "https://survivalandflourishing.fund/"),
    ("P_ASHKIE", "O_SFF", "President & CEO, Survival and Flourishing Corp (joined as Product Manager 2023; CEO later in 2023)", "2023", "", "current", "verified", "https://survivalandflourishing.fund/"),
    ("P_DAVIS_M", "O_RETHINK_PRIORITIES", "CEO", "", "", "current", "verified", "https://rethinkpriorities.org/about-us/"),
    ("P_DUPONT", "O_PUBLIC_FIRST", "Partner", "", "", "current", "memory", ""),
    ("P_WRIDE", "O_PUBLIC_FIRST", "Director of Polling", "", "", "current", "memory", ""),
]

# ---------------------------------------------------------------- check
orgs = load("orgs.csv"); people = load("people.csv"); pfields = list(people[0].keys())
oids = {o["id"] for o in orgs}; pids = {p["id"] for p in people}
by_person, problems = {}, []
for c in careers:
    if len(c) != 8: problems.append(f"{c[0]}: stint has {len(c)} fields, expected 8")
    if c[0] not in pids: problems.append(f"{c[0]}: not in people (add the person to seed_data.py)")
    if c[1] not in oids: problems.append(f"{c[0]}: organization {c[1]} not in orgs (add it to seed_data.py)")
    if c[5] not in ("current", "concurrent", "former"): problems.append(f"{c[0]} > {c[1]}: kind {c[5]!r}")
    if c[6] == "verified" and not c[7]: problems.append(f"{c[0]} > {c[1]}: verified but no evidence_url")
    by_person.setdefault(c[0], []).append(c)
for pid, st in by_person.items():
    if sum(c[5] == "current" for c in st) > 1: problems.append(f"{pid}: more than one current stint")
    if any(c[5] == "current" for c in st) and st[-1][5] != "current": problems.append(f"{pid}: the current stint must be the last row")
if problems:
    for x in problems: print("PROBLEM", x)
    sys.exit(1)

# ---------------------------------------------------------------- apply
orgname = {o["id"]: o["name"] for o in orgs}
for p in people:
    st = by_person.get(p["id"])
    if not st:
        continue
    cur = [c for c in st if c[5] == "current"]
    p["current_org_id"] = cur[-1][1] if cur else ""
    if cur and cur[-1][2]: p["role"] = cur[-1][2]
    if cur:
        p["confidence"] = cur[-1][6]
        if cur[-1][7]: p["evidence_url"] = cur[-1][7]
    also = [c for c in st if c[5] == "concurrent"]
    if also and cur:
        p["role"] = p["role"] + "; also " + "; ".join((c[2] + ", " if c[2] else "") + orgname[c[1]] for c in also)
    former = [c for c in st if c[5] == "former"]
    p["prior_affiliations"] = "; ".join(dict.fromkeys(orgname[c[1]] + (f" ({c[2]})" if c[2] else "") for c in former))
save("people.csv", people, pfields)
save("careers.csv", [dict(zip(["person_id", "org_id", "role", "start", "end", "kind", "confidence", "evidence_url"], c)) for c in careers],
     ["person_id", "org_id", "role", "start", "end", "kind", "confidence", "evidence_url"])

# core: keep each person's one-line summary in step with the derived role
core = load("core.csv"); cfields = list(core[0].keys())
prow = {p["id"]: p for p in people}
for r in core:
    if r["type"] == "person" and r["id"] in by_person:
        p = prow[r["id"]]
        r["summary"] = p["role"] + ((" at " + p["current_org_id"]) if p["current_org_id"] else "")
        r["confidence"] = p["confidence"]; r["url"] = p["evidence_url"] or p["profile_url"]
save("core.csv", core, cfields)
cids = {r["id"] for r in core}

# edges: regenerate works_at / formerly_at from careers (and keep works_at for people who have no career rows)
edges = load("edges.csv"); efields = list(edges[0].keys())
edges = [e for e in edges if e["relation"] not in ("works_at", "formerly_at")]
seen = set()
for c in careers:
    rel = "formerly_at" if c[5] == "former" else "works_at"
    key = (c[0], c[1], rel)
    if key in seen: continue
    seen.add(key)
    edges.append({"source_id": c[0], "target_id": c[1], "relation": rel, "note": c[2] + (f" ({c[3]}–{c[4]})" if (c[3] or c[4]) else "") + (" [concurrent]" if c[5] == "concurrent" else ""), "confidence": c[6], "evidence_url": c[7]})
for p in people:
    if p["id"] not in by_person and p["current_org_id"]:
        edges.append({"source_id": p["id"], "target_id": p["current_org_id"], "relation": "works_at", "note": p["role"], "confidence": p["confidence"], "evidence_url": p["evidence_url"]})
save("edges.csv", edges, efields)

bad = [(e["source_id"], e["target_id"]) for e in edges if e["source_id"] not in cids or e["target_id"] not in cids]
nv = sum(c[6] == "verified" for c in careers)
print(f"careers: {len(careers)} stints for {len(by_person)} people ({nv} verified); orgs {len(orgs)}; people {len(people)}; core {len(core)}; edges {len(edges)}; dangling: {bad}")
if bad: sys.exit(1)
