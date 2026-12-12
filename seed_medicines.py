"""Seed dataset of 40 common Indian medicines for local informational lookup."""

from typing import List, Dict

MEDICINES_SEED: List[Dict[str, str]] = [
    {
        "generic_name": "Paracetamol (Acetaminophen)",
        "common_brands": "Dolo 650, Calpol, Crocin, Pacimol",
        "category": "Analgesic / Antipyretic",
        "uses": "Commonly used to reduce fever and relieve mild-to-moderate pain such as headache, body ache, or toothache.",
        "general_warnings": "Do not exceed the prescribed daily limit; check other cold or pain medicines for duplicate paracetamol to avoid liver strain.",
    },
    {
        "generic_name": "Azithromycin",
        "common_brands": "Azithral 500, Azee, Zathrin",
        "category": "Macrolide Antibiotic",
        "uses": "Prescribed for bacterial infections of the respiratory tract, throat, ear, or skin.",
        "general_warnings": "Complete the full prescribed course; ineffective for viral infections like the common cold. Report severe stomach upset or allergic rash.",
    },
    {
        "generic_name": "Amoxicillin + Clavulanic Acid",
        "common_brands": "Augmentin 625, Moxikind-CV, Clavam",
        "category": "Penicillin Antibiotic",
        "uses": "Used to treat bacterial infections including sinusitis, pneumonia, ear, dental, and urinary tract infections.",
        "general_warnings": "Avoid if allergic to penicillins. Usually taken at the start of a meal to reduce stomach upset; complete the full course.",
    },
    {
        "generic_name": "Pantoprazole",
        "common_brands": "Pan 40, Pantocid, Pantop",
        "category": "Proton Pump Inhibitor (Antacid)",
        "uses": "Reduces stomach acid to manage acidity, heartburn, acid reflux (GERD), and gastritis.",
        "general_warnings": "Typically taken 30–60 minutes before breakfast. Consult a doctor before prolonged daily use.",
    },
    {
        "generic_name": "Pantoprazole + Domperidone",
        "common_brands": "Pan-D, Pantocid DSR, Pantop-D",
        "category": "Antacid + Prokinetic",
        "uses": "Used for acid reflux, bloating, nausea, and indigestion associated with excess stomach acid.",
        "general_warnings": "Swallow capsule whole before a meal; inform your doctor of any heart rhythm conditions.",
    },
    {
        "generic_name": "Cetirizine",
        "common_brands": "Cetzine, Okacet, Alerid, Zyrtec",
        "category": "Antihistamine",
        "uses": "Relieves allergy symptoms such as sneezing, runny nose, watery eyes, and skin itching or hives.",
        "general_warnings": "May cause mild drowsiness in some people; avoid driving or alcohol if sleepy.",
    },
    {
        "generic_name": "Montelukast + Levocetirizine",
        "common_brands": "Montair-LC, Telekast-L, Montek-LC",
        "category": "Antihistamine + Leukotriene Antagonist",
        "uses": "Manages allergic rhinitis, seasonal allergies, and airway inflammation symptoms.",
        "general_warnings": "Usually taken in the evening. Report mood or sleep changes to a physician.",
    },
    {
        "generic_name": "Metformin",
        "common_brands": "Glycomet, Glucophage, Obimet",
        "category": "Antidiabetic (Biguanide)",
        "uses": "Helps control blood sugar levels in Type 2 diabetes mellitus.",
        "general_warnings": "Usually taken with or after meals to minimize stomach upset. Monitor blood sugar and kidney function periodically as advised.",
    },
    {
        "generic_name": "Glimepiride + Metformin",
        "common_brands": "Amaryl M, Glimestar-M, Gemer",
        "category": "Antidiabetic Combination",
        "uses": "Used to manage blood glucose levels in adults with Type 2 diabetes.",
        "general_warnings": "Take with breakfast or the first main meal; do not skip meals to avoid low blood sugar (hypoglycemia).",
    },
    {
        "generic_name": "Atorvastatin",
        "common_brands": "Atorva, Tonact, Storvas, Lipitor",
        "category": "Statin (Lipid-Lowering)",
        "uses": "Lowers LDL cholesterol and triglycerides to reduce cardiovascular risk.",
        "general_warnings": "Report unexplained muscle pain or weakness to a doctor. Avoid excess grapefruit juice and alcohol.",
    },
    {
        "generic_name": "Rosuvastatin",
        "common_brands": "Rosuvas, Rozavel, Crestor",
        "category": "Statin (Lipid-Lowering)",
        "uses": "Helps lower cholesterol and prevent heart and blood vessel complications.",
        "general_warnings": "Take regularly as prescribed; consult a doctor if you experience persistent muscle aches or fatigue.",
    },
    {
        "generic_name": "Telmisartan",
        "common_brands": "Telma 40, Tazloc, Telmikind",
        "category": "Antihypertensive (ARB)",
        "uses": "Used to treat high blood pressure (hypertension) and protect heart and kidney health.",
        "general_warnings": "Not recommended during pregnancy. Stand up slowly to avoid dizziness; monitor blood pressure regularly.",
    },
    {
        "generic_name": "Amlodipine",
        "common_brands": "Amlong, Stamlo, Amlopres",
        "category": "Calcium Channel Blocker",
        "uses": "Manages high blood pressure and angina (chest pain) by relaxing blood vessels.",
        "general_warnings": "May cause mild ankle swelling or flushing. Do not stop abruptly without medical advice.",
    },
    {
        "generic_name": "Ibuprofen",
        "common_brands": "Brufen 400, Ibugesic",
        "category": "NSAID (Pain / Anti-inflammatory)",
        "uses": "Relieves pain, swelling, inflammation, and fever.",
        "general_warnings": "Take after food to protect the stomach. Avoid in active stomach ulcers, severe kidney disease, or late pregnancy.",
    },
    {
        "generic_name": "Ibuprofen + Paracetamol",
        "common_brands": "Combiflam, Flexon, Ibugesic Plus",
        "category": "Analgesic / Antipyretic Combination",
        "uses": "Used for short-term relief of muscle pain, joint ache, toothache, and fever.",
        "general_warnings": "Take with or after meals. Avoid combining with other paracetamol or NSAID painkillers.",
    },
    {
        "generic_name": "Diclofenac",
        "common_brands": "Voveran, Dynapar, Reactin",
        "category": "NSAID (Pain / Anti-inflammatory)",
        "uses": "Treats joint pain, arthritis, sprains, and post-operative inflammation.",
        "general_warnings": "Take after food. Prolonged use may irritate the stomach or affect kidneys; use the lowest effective duration.",
    },
    {
        "generic_name": "Aceclofenac + Paracetamol",
        "common_brands": "Zerodol-P, Hifenac-P, Aceclo Plus",
        "category": "NSAID + Analgesic Combination",
        "uses": "Commonly prescribed for musculoskeletal pain, backache, and dental pain.",
        "general_warnings": "Take after food and avoid alcohol or duplicate paracetamol products.",
    },
    {
        "generic_name": "Omeprazole",
        "common_brands": "Omez, Lomac, Ocid",
        "category": "Proton Pump Inhibitor (Antacid)",
        "uses": "Treats acid reflux, heartburn, and stomach or duodenal ulcers.",
        "general_warnings": "Best taken before breakfast on an empty stomach. Consult a doctor before long-term continuous use.",
    },
    {
        "generic_name": "Rabeprazole + Domperidone",
        "common_brands": "Razo-D, Veloz-D, Cyra-D",
        "category": "Antacid + Prokinetic",
        "uses": "Relieves acidity, reflux, nausea, and upper abdominal discomfort.",
        "general_warnings": "Swallow whole before a meal; do not crush or chew sustained-release capsules.",
    },
    {
        "generic_name": "Cefixime",
        "common_brands": "Taxim-O, Zifi 200, Mahacef",
        "category": "Cephalosporin Antibiotic",
        "uses": "Treats bacterial infections of the urinary tract, throat, tonsils, and respiratory tract.",
        "general_warnings": "Complete the full prescribed duration even if symptoms improve early. Inform your doctor of cephalosporin or penicillin allergies.",
    },
    {
        "generic_name": "Ciprofloxacin",
        "common_brands": "Ciplox 500, Cifran",
        "category": "Fluoroquinolone Antibiotic",
        "uses": "Used for urinary tract, gastrointestinal, and certain respiratory bacterial infections.",
        "general_warnings": "Stay well hydrated; avoid taking with dairy or antacids within 2 hours. Stop and consult a doctor if tendon pain occurs.",
    },
    {
        "generic_name": "Ofloxacin + Ornidazole",
        "common_brands": "O2, Orni-O, Zanocin-OZ",
        "category": "Antibiotic + Antiprotozoal",
        "uses": "Prescribed for mixed bacterial and protozoal gastrointestinal or diarrhea infections.",
        "general_warnings": "Avoid alcohol during treatment and for 48 hours afterward to prevent nausea and flushing.",
    },
    {
        "generic_name": "Metronidazole",
        "common_brands": "Flagyl 400, Metrogyl",
        "category": "Antibacterial / Antiprotozoal",
        "uses": "Treats anaerobic bacterial infections, dental infections, and amoebic gut infections.",
        "general_warnings": "Strictly avoid alcohol while taking this medicine. May cause a metallic taste; take after food.",
    },
    {
        "generic_name": "Famotidine",
        "common_brands": "Famocid, Topcid, Famtac",
        "category": "H2 Blocker (Antacid)",
        "uses": "Reduces stomach acid production for heartburn, acidity, and ulcers.",
        "general_warnings": "Inform your doctor if you have kidney impairment or persistent swallowing difficulty.",
    },
    {
        "generic_name": "Ranitidine",
        "common_brands": "Rantac 150, Aciloc, Zinetac",
        "category": "H2 Blocker (Antacid)",
        "uses": "Historically used for heartburn, acid indigestion, and stomach ulcers.",
        "general_warnings": "Note: Ranitidine has faced regulatory recalls/restrictions in many regions; verify with your pharmacist or doctor regarding safer alternatives like Famotidine.",
    },
    {
        "generic_name": "Ondansetron",
        "common_brands": "Emeset 4, Vomikind, Ondem",
        "category": "Antiemetic",
        "uses": "Prevents and treats nausea and vomiting.",
        "general_warnings": "May occasionally cause mild headache or constipation; consult a doctor if vomiting persists.",
    },
    {
        "generic_name": "Domperidone",
        "common_brands": "Domstal, Vomistop",
        "category": "Prokinetic / Antiemetic",
        "uses": "Relieves nausea, vomiting, and fullness caused by slow stomach emptying.",
        "general_warnings": "Typically taken before meals; use the lowest effective dose and consult a doctor if you have heart rhythm issues.",
    },
    {
        "generic_name": "Cholecalciferol (Vitamin D3)",
        "common_brands": "Uprise-D3, Calcirol, Arachitol",
        "category": "Vitamin Supplement",
        "uses": "Treats and prevents Vitamin D deficiency, supporting bone strength and calcium absorption.",
        "general_warnings": "Follow the exact weekly or daily schedule prescribed; excessive high doses over time can raise blood calcium.",
    },
    {
        "generic_name": "Calcium Carbonate + Vitamin D3",
        "common_brands": "Shelcal 500, Cipcal 500, Gemcal",
        "category": "Mineral + Vitamin Supplement",
        "uses": "Supports bone health and treats calcium deficiency or osteoporosis.",
        "general_warnings": "Take after meals for better absorption; keep a 2-hour gap from iron supplements or thyroid tablets.",
    },
    {
        "generic_name": "Vitamin B-Complex + Vitamin C",
        "common_brands": "Becosules, Cobadex CZS, Neurobion Forte",
        "category": "Nutritional Supplement",
        "uses": "Helps manage vitamin deficiencies, mouth ulcers, fatigue, and nerve health support.",
        "general_warnings": "Harmless bright-yellow urine may occur due to Vitamin B2 (riboflavin); take as directed.",
    },
    {
        "generic_name": "Iron (Ferrous) + Folic Acid",
        "common_brands": "Orofer-XT, Autrin, Livogen",
        "category": "Hematinic (Antianemic)",
        "uses": "Treats or prevents iron-deficiency and folate-deficiency anemia.",
        "general_warnings": "Dark stools are a harmless side effect. Avoid taking simultaneously with tea, coffee, milk, or calcium tablets.",
    },
    {
        "generic_name": "Ambroxol + Guaifenesin + Levosalbutamol",
        "common_brands": "Ascoril LS, Bro-Zedex, Grilinctus-BM",
        "category": "Expectorant / Mucolytic Syrup",
        "uses": "Helps loosen thick mucus and ease chest congestion in wet (productive) cough.",
        "general_warnings": "Measure liquid doses carefully with a dosing cup. May cause mild tremor or fast heartbeat in sensitive individuals.",
    },
    {
        "generic_name": "Dextromethorphan + Chlorpheniramine",
        "common_brands": "Alex, Benadryl DR, TusQ-DX",
        "category": "Cough Suppressant",
        "uses": "Relieves dry, non-productive cough and throat irritation.",
        "general_warnings": "May cause drowsiness; avoid driving and do not exceed the measured dose.",
    },
    {
        "generic_name": "Salbutamol (Albuterol)",
        "common_brands": "Asthalin, Ventolin",
        "category": "Bronchodilator",
        "uses": "Provides quick relief from wheezing, shortness of breath, and bronchospasm in asthma or COPD.",
        "general_warnings": "If you need your rescue inhaler more often than usual, seek medical evaluation promptly.",
    },
    {
        "generic_name": "Budesonide + Formoterol",
        "common_brands": "Foracort, Symbicort, Budamate",
        "category": "Inhaled Corticosteroid + LABA",
        "uses": "Used for ongoing control and prevention of asthma and COPD symptoms.",
        "general_warnings": "Rinse your mouth with water and spit after inhaling to help prevent oral thrush.",
    },
    {
        "generic_name": "Levothyroxine",
        "common_brands": "Thyronorm, Eltroxin",
        "category": "Thyroid Hormone",
        "uses": "Replaces thyroid hormone in hypothyroidism (underactive thyroid).",
        "general_warnings": "Take on an empty stomach early morning with plain water, 30–60 minutes before breakfast and separate from calcium or iron.",
    },
    {
        "generic_name": "Aspirin (Low Dose)",
        "common_brands": "Ecosprin 75, Loprin 75",
        "category": "Antiplatelet",
        "uses": "Used under medical supervision to reduce blood clot risk in cardiovascular conditions.",
        "general_warnings": "May increase bleeding risk; take after food and report unusual bruising or dark stools.",
    },
    {
        "generic_name": "Clopidogrel",
        "common_brands": "Clopilet 75, Plavix, Deplatt",
        "category": "Antiplatelet",
        "uses": "Helps prevent blood clots after heart procedures, stroke, or heart attack.",
        "general_warnings": "Do not stop without consulting your cardiologist or physician; report prolonged bleeding or bruising.",
    },
    {
        "generic_name": "Prednisolone",
        "common_brands": "Wysolone, Omnacortil",
        "category": "Corticosteroid",
        "uses": "Reduces severe inflammation in allergic reactions, asthma flare-ups, and autoimmune conditions.",
        "general_warnings": "Take after food. Do not stop a prolonged course abruptly without medical guidance; follow tapering instructions.",
    },
    {
        "generic_name": "Albendazole",
        "common_brands": "Zentel, Bandy, Noworm",
        "category": "Anthelmintic (Dewormer)",
        "uses": "Treats intestinal parasitic worm infections.",
        "general_warnings": "Often taken as a single or short course with food; avoid during pregnancy unless specifically advised by a doctor.",
    },
]


def seed_medicine_catalog(conn) -> int:
    """Insert the 40-medicine seed dataset if medicine_info is currently empty."""
    existing_count = conn.execute("SELECT COUNT(*) FROM medicine_info").fetchone()[0]
    if existing_count > 0:
        return existing_count

    conn.executemany(
        """
        INSERT INTO medicine_info (
            generic_name, common_brands, category, uses, general_warnings
        ) VALUES (?, ?, ?, ?, ?)
        """,
        [
            (
                item["generic_name"],
                item["common_brands"],
                item["category"],
                item["uses"],
                item["general_warnings"],
            )
            for item in MEDICINES_SEED
        ],
    )
    conn.commit()
    return len(MEDICINES_SEED)
