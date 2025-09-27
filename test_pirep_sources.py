#!/usr/bin/env python3
import requests
import json

print('=== TESTING ALTERNATIVE PIREP SOURCES ===')
print()

# Test different FAA API endpoints
endpoints_to_test = [
    {
        'name': 'FAA ADDS airrep (current)',
        'url': 'https://aviationweather.gov/api/data/airrep?format=json&ids=KPHX'
    },
    {
        'name': 'FAA ADDS airrep (no ids)',  
        'url': 'https://aviationweather.gov/api/data/airrep?format=json'
    },
    {
        'name': 'FAA ADDS pirep',
        'url': 'https://aviationweather.gov/api/data/pirep?format=json&ids=KPHX'
    },
    {
        'name': 'FAA ADDS pirep (no ids)',
        'url': 'https://aviationweather.gov/api/data/pirep?format=json'
    },
    {
        'name': 'Alternative FAA format',
        'url': 'https://aviationweather.gov/cgi-bin/json/PirepJSON.php?id=KPHX'
    },
    {
        'name': 'CheckWX PIREPs',
        'url': 'https://api.checkwx.com/pirep/KPHX'
    }
]

for i, endpoint in enumerate(endpoints_to_test, 1):
    print(f'{i}. Testing {endpoint["name"]}:')
    print(f'   URL: {endpoint["url"]}')
    
    try:
        headers = {'User-Agent': 'AeroLish Test'}
        if 'checkwx.com' in endpoint['url']:
            headers['X-API-Key'] = 'test-key'  # Would need real key
        
        response = requests.get(endpoint['url'], headers=headers, timeout=10)
        print(f'   Status: {response.status_code}')
        
        if response.status_code == 200:
            try:
                data = response.json()
                if isinstance(data, list):
                    print(f'   Result: {len(data)} PIREPs found')
                    if data:
                        sample = data[0]
                        if isinstance(sample, dict):
                            raw_text = sample.get('raw_text', sample.get('report', 'No text field'))
                            print(f'   Sample: {raw_text[:80]}...')
                        else:
                            print(f'   Sample: {str(sample)[:80]}...')
                elif isinstance(data, dict):
                    if 'data' in data:
                        pireps = data['data']
                        print(f'   Result: {len(pireps)} PIREPs in data field')
                        if pireps:
                            sample = pireps[0]
                            raw_text = sample.get('raw_text', sample.get('report', 'No text'))
                            print(f'   Sample: {raw_text[:80]}...')
                    else:
                        print(f'   Result: Dict with keys: {list(data.keys())}')
                else:
                    print(f'   Result: {type(data)} - {str(data)[:100]}...')
            except json.JSONDecodeError:
                print(f'   Result: Non-JSON response: {response.text[:100]}...')
        else:
            print(f'   Error: {response.text[:100]}...')
            
    except Exception as e:
        print(f'   Exception: {e}')
    
    print()

print('=' * 60)
print()

# Test what's actually available on aviationweather.gov
print('Testing what APIs are actually available:')
base_apis = [
    'https://aviationweather.gov/api/data/metar?format=json&ids=KPHX',
    'https://aviationweather.gov/api/data/taf?format=json&ids=KPHX',
    'https://aviationweather.gov/api/data/isigmet?format=json',
    'https://aviationweather.gov/api/data/airsigmet?format=json',
]

for api in base_apis:
    try:
        response = requests.get(api, timeout=10)
        print(f'{api.split("/")[-1].split("?")[0].upper()}: {response.status_code}')
        if response.status_code == 200:
            data = response.json()
            print(f'  Data available: {len(data) if isinstance(data, list) else "non-list"}')
    except Exception as e:
        print(f'{api.split("/")[-1].split("?")[0].upper()}: Error - {e}')

print()
print('=' * 60)

# Check if there's a different PIREP data structure
print('Checking if PIREPs might be in a different endpoint...')
try:
    # Try the main aviation weather API index
    response = requests.get('https://aviationweather.gov/api/', timeout=10)
    print(f'API index status: {response.status_code}')
    if response.status_code == 200:
        content = response.text.lower()
        if 'pirep' in content:
            print('PIREPs mentioned in API documentation')
        if 'airrep' in content:  
            print('AIRREPs mentioned in API documentation')
        print(f'Content preview: {response.text[:200]}...')
except:
    pass