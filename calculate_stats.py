import json
import re
from datetime import datetime

INPUT_FILE = "extracted.json"

#normalizes keys to a common format
def normalize_keys(record):
    normalized = {}
    for k, v in record.items():
        k_lower = k.lower()
        if k_lower in ['state/ut', 'state_ut']:
            normalized['state'] = v
        elif k_lower in ['district']:
            normalized['district'] = v
        elif k_lower in ['date_of_start_of_outbreak', 'date_start', 'date_of_reporting']:
            #prioritizes start date if multiple date fields match
            pass
        
        normalized[k_lower] = v
        
    #explicit mapping
    if 'state/ut' in normalized: normalized['state'] = normalized.pop('state/ut')
    if 'state_ut' in normalized: normalized['state'] = normalized.pop('state_ut')
    if 'date_of_start_of_outbreak' in normalized: normalized['date'] = normalized.pop('date_of_start_of_outbreak')
    if 'date_start' in normalized: normalized['date'] = normalized.pop('date_start')
    
    return normalized

def parse_date(date_str):
    if not date_str or not isinstance(date_str, str):
        return None
    
    #try common formats
    formats = ["%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None

def main():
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

        total_reports = len(records)
        districts = set()
        states = set()
        dates = []

        for rec in records:
            norm_rec = normalize_keys(rec)
            
            # State
            state = norm_rec.get('state')
            if state:
                states.add(state.strip())
                
            # District
            district = norm_rec.get('district')
            if district:
                districts.add(district.strip())
                
            # Date
            date_str = norm_rec.get('date')
            dt = parse_date(date_str)
            if dt:
                dates.append(dt)
            else:
                #fallback to date_of_reporting if start date is missing or invalid
                #checks original record for alternatives
                date_rep = None
                for k in rec.keys():
                    if k.lower() in ['date_of_reporting', 'date_reporting']:
                        date_rep = rec[k]
                        break
                if date_rep:
                    dt_rep = parse_date(date_rep)
                    if dt_rep:
                        dates.append(dt_rep)

        min_date = min(dates) if dates else None
        max_date = max(dates) if dates else None
        
        #format dates for output
        min_date_str = min_date.strftime("%B %Y") if min_date else "Unknown"
        max_date_str = max_date.strftime("%B %Y") if max_date else "Unknown"

        print(f"Number of surveillance reports: {total_reports}")
        print(f"Number of districts covered: {len(districts)}")
        print(f"Number of states / regions: {len(states)}")
        print(f"Time period: {min_date_str} - {max_date_str}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
