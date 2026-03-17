import json
import re
import os
import nltk
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.corpus import wordnet
from nltk import ne_chunk


INPUT_FILE = "extracted.json"
OUTPUT_FILE = "summary_report.txt"
NEWS_OUTPUT_FILE = "news_feed/news_data.json"


#this function checks if the required resources from NLTK are downloaded or not. It downloads them if they are not downloaded
def ensure_nltk_resources():
    resources = ['punkt', 'stopwords', 'wordnet', 'punkt_tab', 'averaged_perceptron_tagger', 'maxent_ne_chunker', 'words']
    for res in resources:
        try:
            if res == 'wordnet':
                nltk.data.find('corpora/wordnet.zip')
            elif 'punkt' in res:
                nltk.data.find(f'tokenizers/{res}')
            elif 'averaged_perceptron_tagger' in res:
                nltk.data.find(f'taggers/{res}')
            elif res == 'maxent_ne_chunker':
                nltk.data.find(f'chunkers/{res}')
            else:
                nltk.data.find(f'corpora/{res}')
        except LookupError:
            print(f"Downloading NLTK resource: {res}")
            nltk.download(res, quiet=True)
ensure_nltk_resources()


#stopwords from the language english are loaded and some custom stopwords related to the domain are added
stop_words = set(stopwords.words('english'))
custom_stops = {
    "cases", "presented", "reported", "were", "from", "patient", "patients",
    "total", "number", "district", "village", "sub-district", "under", "surveillance"
}
stop_words.update(custom_stops)
#lemmatizer is initialized
lemmatizer = WordNetLemmatizer()


#this function expands the set of seeds(initial words, phrases, examples, or data points used to bootstrap, guide, or constrain a larger language processing task) with their synonyms with the help of wordnet and returns a set of lemmatized keywords
def expand_synonyms(seeds):
    expanded = set()
    for seed in seeds:
         #the seed itself is added
        expanded.add(seed)
         #synsets here are the synonyms of the seed
        for syn in wordnet.synsets(seed):
            for lemma in syn.lemmas(): 
                synonym = lemma.name().replace('_', ' ').lower() 
                expanded.add(synonym)
    #lemmatization is done to reduce words to their base form
    lemmatized_keywords = {lemmatizer.lemmatize(k) for k in expanded} 
    return lemmatized_keywords

#seed lists (minimal set of root concepts)
SYMPTOM_SEEDS = {
    "fever", "vomiting", "diarrhea", "pain", "rash", "jaundice", "cough", "nausea",
    "chill", "weakness", "myalgia", "fatigue", "swelling", "hydrophobia"
}

ACTION_SEEDS = {
    "awareness", "education", "chlorination", "survey", "treatment",
    "fogging", "sanitation", "hygiene", "investigate", "vaccination"
}

#the seeds are expanded using synonyms
SYMPTOM_KEYWORDS = expand_synonyms(SYMPTOM_SEEDS)
ACTION_KEYWORDS = expand_synonyms(ACTION_SEEDS)

# Additional manual additions for specific phrases that might not be direct synonyms
# or require specific multi-word matching that single-word synonyms might miss.
# We add back specific complex phrases if they are critical and not caught.
SYMPTOM_KEYWORDS.update({
    "loose stool", "loose motion", "stomach ache", "throat pain", "joint pain", 
    "body ache", "difficulty in swallowing"
})

ACTION_KEYWORDS.update({
    "vector control", "rapid response"
})


#Uses POS Tagging to find Verb+Noun phrases (e.g., "collected samples", "distributed ORS")
def extract_dynamic_actions(text):
    if not text:
        return []
    #removes special characters
    clean_text = re.sub(r'[^a-zA-Z\s]', '', text)
    #tokenizes the text
    tokens = word_tokenize(clean_text)
    #tags the tokens with their part of speech
    tags = nltk.pos_tag(tokens)
    
    actions = []
    
    #some verbs and nouns are ignored in order to filter out non-action phrases
    ignore_verbs = {
        'is', 'are', 'was', 'were', 'has', 'have', 'be', 'been', 'being', #auxiliary verbs
        'reported', 'presented', 'started', 'involving', 'affected', 'suffering', 'complained', #context
        'consuming', 'eating', 'drinking', 'taking', #causes
        'tested', 'found', 'confirmed', 'showed', 'revealed', 'collected', 'sent', #labs/status
        'died', 'admitted', 'discharged', 'recovered' #status
    }
    
    ignore_nouns = {
        'food', 'water', 'meal', 'consumption', #causes
        'pain', 'fever', 'vomiting', 'loose', 'stools', 'diarrhea', 'abdomen', 'stomach', 'nausea', #symptoms
        'cases', 'deaths', 'samples', 'results', 'report', 'outbreak', 'disease', 'village', 'district', 'area', 'areas', #meta
        'positive', 'negative', 'growth', 'organism', 'culture', 'test', #labs/status
        'paratyphoid', 'salmonella', 'cholera', 'dengue', 'malaria' #diseases
    }

    #grammar rule:- look for verbs followed by nouns
    for i in range(len(tags) - 1):
        #assigning the word and its tag to w1, t1 and w2, t2 respectively
        w1, t1 = tags[i]
        w2, t2 = tags[i+1]
        
        #checking if first word's tag starts with 'VB' i.e. is a verb and second word's tag starts with 'NN' i.e. is a noun
        if t1.startswith('VB') and t2.startswith('NN'):
            w1_lower = w1.lower()
            w2_lower = w2.lower()
            
            #if the words are already blacklisted, then skip them
            if w1_lower in ignore_verbs or w2_lower in ignore_nouns:
                continue
                
            #filter distinct short words or single letters (e.g., 'a' in 'affected a')
            if len(w1) < 3 or len(w2) < 3:
                continue

            actions.append(f"{w1_lower} {w2_lower}")
                 
    return list(set(actions))


#finds the most 'informative' sentence in the text using simple frequency scoring.
def extract_key_sentence(text):
    if not text:
        return ""
        
    #tokenizing the text
    sentences = sent_tokenize(text)
    if len(sentences) <= 1:
        #ignore if the sentence's too short
        return "" 
        
    #score sentences based on unique words (ignoring common stopwords/boilerplate)
    best_sent = ""
    max_score = 0
    
    boilerplate = ["cases", "reported", "district", "village", "samples", "sent", "tested", "negative", "positive"]
    
    #words that indicate this sentence is just listing actions OR lab details (already covered)
    redundancy_identifiers = [
        "awareness", "camp", "measure", "distributed", "survey", "chlorination", "fogging", "education", "team", "visited", #actions
        "sample", "tested", "collected", "sent", "dphl", "laboratory", "analyzed" #labs
    ]
    
    for sent in sentences:
        #skip sentences that are redundant (actions or labs)
        if any(term in sent.lower() for term in redundancy_identifiers):
            continue

        #tokenizing the sentence 
        words = word_tokenize(sent.lower())
        score = 0

        #scoring the sentence
        for w in words:
            #ignoring common stopwords/boilerplate
            if w not in stop_words and w not in boilerplate and len(w) > 3:
                score += 1
        #updating the best sentence
        if score > max_score:
            max_score = score
            best_sent = sent
            
    #arbitrary threshold to avoid returning junk
    if max_score > 3: 
        return best_sent
    return ""


#converts to lower case, tokenizes, removes stopwords, and lemmatizes text. Returns a cleaned string
def preprocess_text(text):
    if not text:
        return ""
    
    #converts to lower case
    text = text.lower()

    #removes special characters
    text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
    
    #tokenizes the text
    tokens = word_tokenize(text)
    
    #removes stopwords and lemmatizes the text
    cleaned_tokens = [lemmatizer.lemmatize(word) for word in tokens if word not in stop_words]
    
    return " ".join(cleaned_tokens)



#Tries to extract a locality using NER (Named Entity Recognition). Falls back to simple heuristics (Village/PHC) if NER fails.
def extract_locality(text):
    if not text:
        return None
        
    locality_candidates = []
    
    #clean text for NER (Keep punctuation for sentence structure, but cleaner)
    #ne_chunk works best on proper cased text.
    cleaned = text.strip()
    
    #simple heuristic fallback (The old reliable regex)
    #we do this first because if there is an explicit "Village X", that's usually the best granular location.
    #regex pattern to match "Village X", "PHC X", "SC X", "HSC X", "Ward X", "Colony X"
    regex_matches = re.finditer(r'([A-Za-z]+)\s+(Village|PHC|SC|HSC|Ward|Colony)', cleaned, re.IGNORECASE)
    for match in regex_matches:
        name = match.group(1)
        suffix = match.group(2)
        if name.lower() not in ['from', 'at', 'in', 'near', 'under', 'visited', 'affected']:
            locality_candidates.append(f"{name} {suffix}")
            
    #NER Extraction (Core NLP)
    #Tokenize and Tag
    try:
        #tokenizing the text
        tokens = word_tokenize(cleaned)
        #tagging the tokens
        tags = nltk.pos_tag(tokens)
        #chunking the tags
        chunks = ne_chunk(tags)
        
        #extracting the locality
        for chunk in chunks:
            if hasattr(chunk, 'label') and chunk.label() == 'GPE':
                #extract the entity name
                entity = " ".join(c[0] for c in chunk)
                #filter out obvious state/district names if possible, but for now just gather them
                if len(entity) > 3 and entity.lower() not in ['india', 'state', 'district']:
                     locality_candidates.append(entity)
    except Exception as e:
        #fallback if NER resources fail
        pass

    if not locality_candidates:
        return None
        
    #prioritize "Village" matches if available, otherwise take the first GPE(Government Place)
    #we prefer the longest specific match
    best_loc = max(locality_candidates, key=len)
    return best_loc


#extracts symptoms from the text using keyword matching
def extract_symptoms(text):
    if not text:
        return None

    #preprocessing the text
    processed_text = preprocess_text(text)
    found_symptoms = set()
    
    #check for keywords in the processed text
    for symptom in SYMPTOM_KEYWORDS:
        #check if the symptom phrase is in the text
        if symptom in processed_text:
            found_symptoms.add(symptom)
            
    if not found_symptoms:
        return None
    return sorted(list(found_symptoms))


#extracts age group from the text using regex
def extract_age_group(text):
    #search for age group in the text
    #regex pattern to match age groups
    match = re.search(r'((?:\d+\-)?\d+\s*(?:years?|yrs?|months?))|children|adults|all age groups', text, re.IGNORECASE)
    if match:
        return match.group(0).strip()
    return None


#extracts lab results from the text using keyword matching
def extract_lab_results(text):
    if not text:
        return "Laboratory details were not specified."
        
    #use NLTK sentence tokenizer
    sentences = sent_tokenize(text)
    
    #extract relevant sentences
    triggers = ["sample", "tested", "positive", "negative", "ELISA", "PCR", "culture", "blood", "stool", "serum", "growth"]
    relevant_sentences = [s.strip() for s in sentences if any(t in s.lower() for t in triggers)]
    
    if not relevant_sentences:
        return "Laboratory details were not specified."
        
    full_text = " ".join(relevant_sentences)
    
    #improve readability replacements
    replacements = [
        (r"did not show growth of any pathogenic organism", "tested negative for pathogens"),
        (r"found unfit for potable purpose", "were found unfit for consumption"),
        (r"found to be unfit for drinking", "were deemed unsafe for drinking"),
        (r"found fit for potable purpose", "were found safe for consumption"),
        (r"found to be potable", "were confirmed potable"),
        (r"came positive for", "tested positive for"),
        (r"found positive for", "tested positive for"),
        (r"tested positive for", "tested positive for"),
        (r"were collected and sent to", "were sent to"),
        (r"were sent to", "were sent to"),
        (r"Samples", "samples"),
        (r"samples", "samples"),
    ]
    
    #apply replacements
    for old, new in replacements:
        full_text = re.sub(old, new, full_text, flags=re.IGNORECASE)
    
    #remove extra whitespace
    full_text = re.sub(r'\s+', ' ', full_text)
    return full_text


#extracts actions from the text using keyword matching
def extract_actions(text):
    if not text:
        return "standard containment protocols"
        
    processed_text = preprocess_text(text)
    found_phrases = set()
    
    action_map = {
        "investigate": "Rapid Response Team investigation",
        "investigation": "Rapid Response Team investigation",
        "awareness": "health awareness campaigns",
        "education": "health awareness campaigns",
        "chlorination": "sanitation & chlorination",
        "sanitation": "sanitation measures",
        "hygiene": "hygiene promotion",
        "vector": "vector control surveys",
        "fogging": "fogging operations",
        "vaccination": "vaccination drives",
        "treatment": "symptomatic treatment",
        "survey": "health survey"
    }
    
    #define categories (Generic vs Specific)
    generic_keys = {"investigate", "investigation", "awareness", "education", "survey"}
    
    found_phrases_specific = set()
    found_phrases_generic = set()
    
    #check strict phrases first using a different loop to categorize
    if "vector control" in processed_text:
        found_phrases_specific.add("vector control surveys")
    if "rapid response" in processed_text:
        found_phrases_generic.add("Rapid Response Team investigation")

    #check seeds/mapped words
    for key, phrase in action_map.items():
        #get synonyms for this key
        syns = expand_synonyms({key})
        if any(s in processed_text for s in syns):
            if key in generic_keys:
                found_phrases_generic.add(phrase)
            else:
                found_phrases_specific.add(phrase)
       
    #POS TAGGING INJECTION
    #add dynamic actions found via grammar (treat as specific)
    dynamic = extract_dynamic_actions(text)
    
    #filter dynamic actions
    added_dynamic = 0
    clean_dynamic = []
    
    #only add dynamic phrases that are NOT just generic words
    for da in dynamic:
        if not any(g in da for g in ["investigation", "awareness", "survey", "team", "visit"]):
            clean_dynamic.append(da)


    #if we have specific actions (chlorination, fogging, dynamic ones), use ONLY them.
    #if we lack specific actions, fallback to generic ones.
    
    final_actions = []
    
    #add manual specific actions
    final_actions.extend(list(found_phrases_specific))
    
    #add dynamic actions (up to 2)
    final_actions.extend(clean_dynamic[:2])
    
    #if we still have very few (0 or 1) actions, add generics to fill the gap.
    #but if we have 2+ specific actions, drop the generics to avoid boilerplate.
    if len(final_actions) < 2:
        final_actions.extend(list(found_phrases_generic))
        
    if not final_actions:
        return "standard containment protocols"
    
    #determine distinct unique phrases
    final_pd = sorted(list(set(final_actions)), key=len, reverse=True)
    
    if len(final_pd) == 1:
        return final_pd[0]
    return ", ".join(final_pd[:-1]) + ", and " + final_pd[-1]


#generates a journalistic text summary and structured news data.
def process_record(record):

    #convert record to lowercase keys
    keys = {k.lower(): v for k, v in record.items()}
    
    #extract basic info i.e. state, district, disease, cases, deaths, start date, status, comments
    state = keys.get('state/ut', keys.get('state_ut', 'Unknown State'))
    district = keys.get('district', 'Unknown District')
    disease = keys.get('disease', 'Unknown Disease')
    cases = int(keys.get('no_of_cases', keys.get('cases', 0)))
    deaths = int(keys.get('no_of_deaths', keys.get('deaths', 0)))
    start_date = keys.get('date_of_start_of_outbreak', keys.get('date_start', 'Unknown Date'))
    status = keys.get('current_status', keys.get('status', 'Unknown Status'))
    raw_comments = keys.get('comments/action_taken', keys.get('comments', ''))
    
    #for extraction, we use raw comments then process inside extractors
    #extract locality, lab results, actions
    locality = extract_locality(raw_comments)
    lab_results = extract_lab_results(raw_comments)
    actions = extract_actions(raw_comments)
    
    #construct location string
    loc_str = f"{locality}, {district}" if locality else f"{district}"
    
    #narrative construction
    opening = f"Authorities in {state} reported a {disease} outbreak in {loc_str} (started {start_date}), with {cases} cases and {deaths} deaths."
    if deaths == 0:
        opening = f"Authorities in {state} reported a {disease} outbreak in {loc_str} (started {start_date}), involving {cases} cases and no fatalities."
        
    #lab results construction
    lab_text = f"Labs: {lab_results}" if not lab_results.lower().startswith("lab") else lab_results
    
    #summary construction
    summary = (
        f"{opening} Status: {status}. "
        f"{lab_text} "
        f"Response: {actions}."
    )
    
    #remove extra whitespace
    summary = re.sub(r'\s+', ' ', summary).strip()
    
    #headline generator
    prefix = ""

    #determine headline severity
    if deaths > 0:
        prefix = "Fatal"
    elif cases >= 50:
        prefix = "Major"
    elif cases < 10:
        prefix = "Minor"
        
    #pathogen specificity (journalistic upgrade)
    #if the report is generic, but labs confirm a specific pathogen, use the specific name.
    headline_disease = disease
    lower_lab = lab_results.lower()
    lower_disease = disease.lower()
    
    #mapping generic terms to specific if found in labs
    if lower_disease in ["acute diarrheal disease", "food poisoning", "acute gastroenteritis", "fever", "fever with rash", "jaundice"]:
        if "cholera" in lower_lab or "vibrio" in lower_lab:
            headline_disease = "Cholera"
        elif "norovirus" in lower_lab:
            headline_disease = "Norovirus"
        elif "salmonella" in lower_lab:
             headline_disease = "Salmonella" # Common for typhoid/food poisoning
        elif "shigella" in lower_lab:
             headline_disease = "Shigella"
        elif "hepatitis a" in lower_lab or "hav" in lower_lab:
             headline_disease = "Hepatitis A"
        elif "hepatitis e" in lower_lab or "hev" in lower_lab:
             headline_disease = "Hepatitis E"
        elif "measles" in lower_lab:
             headline_disease = "Measles"
        elif "chickenpox" in lower_lab or "varicella" in lower_lab:
             headline_disease = "Chickenpox"
        elif "dengue" in lower_lab:
             headline_disease = "Dengue"
        elif "chikungunya" in lower_lab:
             headline_disease = "Chikungunya"
        elif "leptospirosis" in lower_lab:
             headline_disease = "Leptospirosis"
        elif "rabies" in lower_lab:
             headline_disease = "Rabies"

    #use specific locality if available and short enough, otherwise district
    location_tag = locality if locality and len(locality) < 20 else district
    
    #status context check
    status_tag = ""
    if "control" in status.lower():
        status_tag = "- Now Contained"
        
    #action highlighting
    action_tag = ""
    if "vaccination" in actions.lower():
         action_tag = " - Vaccination Drive"
    
    headline = f"{prefix} {headline_disease} Outbreak in {location_tag} {status_tag}{action_tag}".strip()

    #clean up double spaces if prefix/status is empty
    headline = re.sub(r'\s+', ' ', headline)
    
    #standardized Date (ISO 8601)
    iso_date = start_date
    try:
        #assuming input is likely DD-MM-YYYY or DD/MM/YYYY
        if re.match(r'\d{2}-\d{2}-\d{4}', start_date):
            d, m, y = start_date.split('-')
            iso_date = f"{y}-{m}-{d}"
        elif re.match(r'\d{2}/\d{2}/\d{4}', start_date):
            d, m, y = start_date.split('/')
            iso_date = f"{y}-{m}-{d}"
    except:
        pass #keep original if parsing fails

    #smart categorization
    category = "Other"
    disease_lower = headline_disease.lower()
    if any(x in disease_lower for x in ['cholera', 'diarrhea', 'gastroenteritis', 'hepatitis', 'typhoid', 'dysentery', 'poisoning']):
        category = "Water/Food Borne"
    elif any(x in disease_lower for x in ['dengue', 'malaria', 'chikungunya', 'zika', 'encephalitis', 'filaria', 'scrub typhus']):
        category = "Vector Borne"
    elif any(x in disease_lower for x in ['measles', 'mumps', 'rubella', 'chickenpox', 'diphtheria', 'influenza', 'covid', 'respiratory']):
        category = "Airborne/Vaccine Preventable"
    elif any(x in disease_lower for x in ['rabies', 'anthrax', 'leptospirosis']):
        category = "Zoonotic"

    #severity score (0-100)
    #heuristic: deaths have high weight (20 pts each), cases have low weight (1 pts each)
    #cap at 100.
    severity = min(100, int((deaths * 20) + (cases * 1)))
    if deaths > 0:
        severity = max(severity, 50) #fatalities imply at least moderate severity (50+)
    
    news_entry = {
        "headline": headline,
        "date": iso_date,
        "original_date": start_date, # Keep original for reference
        "location": f"{district}, {state}",
        "category": category,
        "severity": severity,
        "summary": summary,
        "status": status,
        "cases": str(cases),
        "deaths": str(deaths)
    }
    
    return summary, news_entry


def main():
    print(f"Reading from {INPUT_FILE}...")
    
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        if isinstance(data, dict) and "outbreaks" in data:
            records = data["outbreaks"]
        elif isinstance(data, list):
            records = data
        else:
            print("Unknown JSON structure.")
            return

        print(f"Processing {len(records)} records...")
        
        #ensure output directory exists
        os.makedirs(os.path.dirname(NEWS_OUTPUT_FILE), exist_ok=True)
        
        news_data_list = []
        
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
            for rec in records:
                summary, news_entry = process_record(rec)
                f.write(summary + "\n\n")
                news_data_list.append(news_entry)
        
        with open(NEWS_OUTPUT_FILE, 'w', encoding='utf-8') as f:
            json.dump(news_data_list, f, indent=2)
            
        print(f"Success! Text report: {OUTPUT_FILE}")
        print(f"Success! JSON Feed: {NEWS_OUTPUT_FILE}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
