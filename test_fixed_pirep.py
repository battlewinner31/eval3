#!/usr/bin/env python3
import requests

print('=== TESTING FIXED PIREP API CALLS ===')
print()

# Test the exact formats we're now using
test_cases = [
    {
        'name': 'Radial distance format',
        'url': 'https://aviationweather.gov/api/data/pirep?format=json&ids=KPHX&radial=50'
    },
    {
        'name': 'Station string format', 
        'url': 'https://aviationweather.gov/api/data/pirep?format=json&stationString=KPHX&radialDistance=50'
    },
    {
        'name': 'Bounding box format (Phoenix area)',
        'url': 'https://aviationweather.gov/api/data/pirep?format=json&bbox=32.6,-113.0,34.4,-111.0'
    },
    {
        'name': 'General area PIREPs (US)',
        'url': 'https://aviationweather.gov/api/data/pirep?format=json&bbox=25,-125,50,-65'
    }
]

for i, test in enumerate(test_cases, 1):
    print(f'{i}. Testing {test["name"]}:')
    print(f'   URL: {test["url"]}')
    
    try:
        response = requests.get(test['url'], timeout=15)
        print(f'   Status: {response.status_code}')
        
        if response.status_code == 200:
            try:
                data = response.json()
                if isinstance(data, list):
                    print(f'   ✅ Success: {len(data)} PIREPs found')
                    if data:
                        sample = data[0]
                        raw_text = sample.get('raw_text', 'No raw_text field')
                        receipt_time = sample.get('receipt_time', 'No time')
                        print(f'   Sample: {raw_text[:80]}...')
                        print(f'   Time: {receipt_time}')
                        
                        # Look for Phoenix area PIREPs specifically
                        phoenix_reports = 0
                        for pirep in data:
                            text = pirep.get('raw_text', '').upper()
                            if any(keyword in text for keyword in ['PHX', 'PHOENIX', 'KPHX']):
                                phoenix_reports += 1
                        
                        if phoenix_reports > 0:
                            print(f'   🎯 {phoenix_reports} Phoenix-specific PIREPs found!')
                        
                    break  # Stop on first success
                else:
                    print(f'   ❌ Unexpected format: {type(data)}')
            except Exception as parse_error:
                print(f'   ❌ Parse error: {parse_error}')
        else:
            print(f'   ❌ Error {response.status_code}: {response.text[:100]}...')
            
    except Exception as e:
        print(f'   ❌ Request failed: {e}')
    
    print()

print('=' * 60)

# Now test our updated function
print('Testing our updated get_pirep_data function:')
try:
    from app import get_pirep_data
    pireps = get_pirep_data('KPHX')
    print(f'Result: {len(pireps)} PIREPs returned')
    for i, pirep in enumerate(pireps):
        print(f'  PIREP {i+1}: {pirep[:100]}...')
except Exception as e:
    print(f'Function test failed: {e}')