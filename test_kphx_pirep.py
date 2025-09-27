#!/usr/bin/env python3
import requests
import json
from datetime import datetime

print('=== TESTING KPHX PIREPs SPECIFICALLY ===')
print(f'Test time: {datetime.now()}')
print()

# Test 1: Direct API call to FAA
print('1. Testing FAA PIREP API directly for KPHX:')
try:
    url = "https://aviationweather.gov/api/data/airrep?format=json&ids=KPHX"
    print(f'URL: {url}')
    response = requests.get(url, timeout=15)
    print(f'Status Code: {response.status_code}')
    
    if response.status_code == 200:
        data = response.json()
        print(f'Response type: {type(data)}')
        print(f'Number of reports: {len(data) if isinstance(data, list) else "not a list"}')
        
        if isinstance(data, list) and len(data) > 0:
            print('Found PIREPs!')
            for i, pirep in enumerate(data[:3]):  # Show first 3
                print(f'  PIREP {i+1}:')
                print(f'    Raw text: {pirep.get("raw_text", "No raw_text field")[:100]}...')
                print(f'    Receipt time: {pirep.get("receipt_time", "No receipt_time")}')
                print(f'    All keys: {list(pirep.keys())}')
                print()
        else:
            print('No PIREPs found in response')
            if isinstance(data, list):
                print('Empty list returned')
            else:
                print(f'Response content: {str(data)[:200]}...')
    else:
        print(f'API Error: {response.status_code}')
        print(f'Response: {response.text[:200]}...')
        
except Exception as e:
    print(f'Request failed: {e}')

print()
print('=' * 50)

# Test 2: Using our app function
print('2. Testing our get_pirep_data function:')
try:
    from app import get_pirep_data
    pireps = get_pirep_data('KPHX')
    print(f'Our function returned: {len(pireps)} PIREPs')
    if pireps:
        for i, pirep in enumerate(pireps):
            print(f'  PIREP {i+1}: {pirep[:100]}...')
    else:
        print('No PIREPs returned by our function')
except Exception as e:
    print(f'Function test failed: {e}')

print()
print('=' * 50)

# Test 3: Test broader area search
print('3. Testing broader PIREPs (no specific airport):')
try:
    url = "https://aviationweather.gov/api/data/airrep?format=json"
    response = requests.get(url, timeout=15)
    print(f'Status Code: {response.status_code}')
    
    if response.status_code == 200:
        data = response.json()
        print(f'Total PIREPs available: {len(data) if isinstance(data, list) else "not a list"}')
        
        if isinstance(data, list) and len(data) > 0:
            # Look for any Phoenix area PIREPs
            phoenix_pireps = []
            for pirep in data:
                raw_text = pirep.get('raw_text', '')
                if 'PHX' in raw_text or 'PHOENIX' in raw_text.upper() or 'KPHX' in raw_text:
                    phoenix_pireps.append(pirep)
            
            print(f'Phoenix-area PIREPs found: {len(phoenix_pireps)}')
            for i, pirep in enumerate(phoenix_pireps[:2]):
                print(f'  Phoenix PIREP {i+1}: {pirep.get("raw_text", "")[:100]}...')
        else:
            print('No PIREPs available anywhere')
            
except Exception as e:
    print(f'Broader search failed: {e}')

print()
print('=' * 50)

# Test 4: Test with different time ranges
print('4. Testing with time parameters:')
try:
    from datetime import datetime, timedelta
    now = datetime.utcnow()
    hours_ago = now - timedelta(hours=6)
    
    url = f"https://aviationweather.gov/api/data/airrep?format=json&date={hours_ago.strftime('%Y%m%d_%H%M')}&ids=KPHX"
    print(f'URL with time: {url}')
    response = requests.get(url, timeout=15)
    print(f'Status Code: {response.status_code}')
    
    if response.status_code == 200:
        data = response.json()
        print(f'PIREPs with time filter: {len(data) if isinstance(data, list) else "error"}')
        if isinstance(data, list) and data:
            print(f'Sample: {data[0].get("raw_text", "")[:100]}...')
            
except Exception as e:
    print(f'Time-filtered search failed: {e}')