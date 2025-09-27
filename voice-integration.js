// Voice Integration Module for AeroLish
// Converts speech input like "bangalore to delhi" to ICAO codes "VOBL,VIDP"

class VoiceIntegration {
    constructor(inputElementId, buttonElementId = null) {
        this.inputElement = document.getElementById(inputElementId);
        this.buttonElement = buttonElementId ? document.getElementById(buttonElementId) : null;
        this.recognition = null;
        this.isRecording = false;
        this.statusElement = null;
        
        // Comprehensive airport mapping from VOICE-MODEL with special focus on Indian airports
        this.airportMapping = {
            // Major Indian airports (comprehensive)
            'delhi': 'VIDP', 'new delhi': 'VIDP', 'del': 'VIDP',
            'mumbai': 'VABB', 'bombay': 'VABB', 'bom': 'VABB',
            'bangalore': 'VOBL', 'bengaluru': 'VOBL', 'blr': 'VOBL',
            'chennai': 'VOMM', 'madras': 'VOMM', 'maa': 'VOMM',
            'kolkata': 'VECC', 'calcutta': 'VECC', 'ccu': 'VECC',
            'hyderabad': 'VOHS', 'hyd': 'VOHS',
            'pune': 'VAPO', 'pnq': 'VAPO',
            'ahmedabad': 'VAAH', 'amd': 'VAAH',
            'kochi': 'VOCI', 'cochin': 'VOCI', 'cok': 'VOCI',
            'goa': 'VOGO', 'goi': 'VOGO',
            'jaipur': 'VIJP', 'jai': 'VIJP',
            'lucknow': 'VILK', 'lko': 'VILK',
            'bhubaneswar': 'VEBS', 'bbs': 'VEBS',
            'chandigarh': 'VICG', 'ixc': 'VICG',
            'coimbatore': 'VOCB', 'cjb': 'VOCB',
            'nagpur': 'VANP', 'nag': 'VANP',
            'thiruvananthapuram': 'VOTV', 'trivandrum': 'VOTV', 'trv': 'VOTV',
            'varanasi': 'VEBN', 'vns': 'VEBN',
            'amritsar': 'VIAR', 'asr': 'VIAR',
            'srinagar': 'VISR', 'sxr': 'VISR',
            'patna': 'VEPT', 'pat': 'VEPT',
            'raipur': 'VERP', 'rpr': 'VERP',
            'indore': 'VAID', 'idr': 'VAID',
            'visakhapatnam': 'VOVZ', 'vizag': 'VOVZ', 'vzg': 'VOVZ',
            'mangalore': 'VOML', 'ixe': 'VOML',
            'calicut': 'VOCL', 'kozhikode': 'VOCL', 'ccj': 'VOCL',
            'madurai': 'VOMD', 'ixm': 'VOMD',
            'tiruchirapalli': 'VOTR', 'trichy': 'VOTR', 'tru': 'VOTR',
            
            // Major international airports
            'dubai': 'OMDB', 'dxb': 'OMDB',
            'singapore': 'WSSS', 'changi': 'WSSS', 'sin': 'WSSS',
            'london': 'EGLL', 'heathrow': 'EGLL', 'lhr': 'EGLL',
            'new york': 'KJFK', 'jfk': 'KJFK', 'kennedy': 'KJFK',
            'los angeles': 'KLAX', 'lax': 'KLAX', 'la': 'KLAX',
            'paris': 'LFPG', 'charles de gaulle': 'LFPG', 'cdg': 'LFPG',
            'amsterdam': 'EHAM', 'schiphol': 'EHAM', 'ams': 'EHAM',
            'frankfurt': 'EDDF', 'fra': 'EDDF',
            'tokyo': 'RJTT', 'haneda': 'RJTT', 'hnd': 'RJTT',
            'hong kong': 'VHHH', 'hkg': 'VHHH',
            'sydney': 'YSSY', 'syd': 'YSSY',
            'toronto': 'CYYZ', 'yyz': 'CYYZ',
            
            // Major Middle Eastern airports
            'abu dhabi': 'OMAA', 'auh': 'OMAA',
            'doha': 'OTHH', 'doh': 'OTHH',
            'kuwait': 'OKBK', 'kwi': 'OKBK',
            'riyadh': 'OERK', 'ruh': 'OERK',
            'jeddah': 'OEJN', 'jed': 'OEJN',
            'muscat': 'OOMS', 'mct': 'OOMS',
            'bahrain': 'OBBI', 'bah': 'OBBI',
            
            // Major Southeast Asian airports
            'bangkok': 'VTBS', 'suvarnabhumi': 'VTBS', 'bkk': 'VTBS',
            'kuala lumpur': 'WMKK', 'kul': 'WMKK',
            'jakarta': 'WIII', 'soekarno hatta': 'WIII', 'cgk': 'WIII',
            'manila': 'RPLL', 'ninoy aquino': 'RPLL', 'mnl': 'RPLL',
            'ho chi minh': 'VVTS', 'saigon': 'VVTS', 'sgn': 'VVTS',
            
            // Major European airports
            'madrid': 'LEMD', 'mad': 'LEMD',
            'rome': 'LIRF', 'fiumicino': 'LIRF', 'fco': 'LIRF',
            'milan': 'LIMC', 'malpensa': 'LIMC', 'mxp': 'LIMC',
            'zurich': 'LSZH', 'zur': 'LSZH',
            'vienna': 'LOWW', 'vie': 'LOWW',
            'brussels': 'EBBR', 'bru': 'EBBR',
            'munich': 'EDDM', 'muc': 'EDDM',
            'istanbul': 'LTFM', 'ataturk': 'LTFM', 'ist': 'LTFM',
            
            // Major US airports
            'chicago': 'KORD', 'ohare': 'KORD', 'ord': 'KORD',
            'atlanta': 'KATL', 'atl': 'KATL',
            'dallas': 'KDFW', 'dfw': 'KDFW',
            'denver': 'KDEN', 'den': 'KDEN',
            'san francisco': 'KSFO', 'sfo': 'KSFO',
            'seattle': 'KSEA', 'sea': 'KSEA',
            'miami': 'KMIA', 'mia': 'KMIA',
            'boston': 'KBOS', 'bos': 'KBOS',
            'las vegas': 'KLAS', 'vegas': 'KLAS', 'las': 'KLAS',
            
            // Major East Asian airports
            'seoul': 'RKSI', 'incheon': 'RKSI', 'icn': 'RKSI',
            'beijing': 'ZBAA', 'capital': 'ZBAA', 'pek': 'ZBAA',
            'shanghai': 'ZSPD', 'pudong': 'ZSPD', 'pvg': 'ZSPD',
            'taipei': 'RCTP', 'taoyuan': 'RCTP', 'tpe': 'RCTP',
            
            // Other important airports
            'cairo': 'HECA', 'cai': 'HECA',
            'johannesburg': 'FAOR', 'or tambo': 'FAOR', 'jnb': 'FAOR',
            'sao paulo': 'SBGR', 'guarulhos': 'SBGR', 'gru': 'SBGR',
            'mexico city': 'MMMX', 'mex': 'MMMX',
            'vancouver': 'CYVR', 'yvr': 'CYVR'
        };
        
        this.init();
    }
    
    init() {
        if (this.isSupported()) {
            this.setupRecognition();
            if (this.buttonElement) {
                this.createMicrophoneButton();
            }
        } else {
            console.warn('Speech recognition not supported in this browser');
        }
    }
    
    isSupported() {
        return ('webkitSpeechRecognition' in window) || ('SpeechRecognition' in window);
    }
    
    setupRecognition() {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        this.recognition = new SpeechRecognition();
        
        this.recognition.continuous = false;
        this.recognition.interimResults = false;
        this.recognition.lang = 'en-US';
        this.recognition.maxAlternatives = 3;
        
        this.recognition.onstart = () => {
            this.isRecording = true;
            this.updateButtonState(true);
            this.showStatus('Listening... Say two airport names');
            console.log('Voice recording started');
        };
        
        this.recognition.onend = () => {
            this.isRecording = false;
            this.updateButtonState(false);
            setTimeout(() => this.hideStatus(), 3000);
            console.log('Voice recording ended');
        };
        
        this.recognition.onresult = (event) => {
            const transcript = event.results[0][0].transcript.toLowerCase().trim();
            console.log('Speech recognition result:', transcript);
            
            this.showStatus(`Heard: "${transcript}"`);
            
            const icaoCodes = this.convertSpeechToICAO(transcript);
            if (icaoCodes) {
                this.inputElement.value = icaoCodes;
                this.showStatus(`Converted to: ${icaoCodes}. Searching...`, 'success');
                
                // Automatically trigger search after a short delay
                setTimeout(() => {
                    const searchButton = document.getElementById('analyzeBtn');
                    if (searchButton) {
                        searchButton.click();
                    }
                }, 1000);
            } else {
                this.showStatus(`Could not identify airports from: "${transcript}"`, 'error');
            }
        };
        
        this.recognition.onerror = (event) => {
            console.error('Speech recognition error:', event.error);
            let errorMsg = 'Speech recognition failed. ';
            switch(event.error) {
                case 'no-speech':
                    errorMsg += 'No speech detected. Please try again.';
                    break;
                case 'audio-capture':
                    errorMsg += 'Microphone not available.';
                    break;
                case 'not-allowed':
                    errorMsg += 'Microphone permission denied.';
                    break;
                case 'network':
                    errorMsg += 'Network error occurred.';
                    break;
                default:
                    errorMsg += 'Please try again.';
            }
            this.showStatus(errorMsg, 'error');
        };
    }
    
    createMicrophoneButton() {
        // Update existing button or create inline microphone button
        if (!this.buttonElement.querySelector('.mic-icon')) {
            const micIcon = document.createElement('span');
            micIcon.className = 'mic-icon';
            micIcon.innerHTML = '🎤';
            micIcon.title = 'Voice input - Say two airport names';
            micIcon.style.cssText = `
                margin-left: 8px;
                cursor: pointer;
                padding: 4px 8px;
                border-radius: 4px;
                transition: all 0.2s ease;
                display: inline-block;
            `;
            
            micIcon.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                this.toggleRecording();
            });
            
            this.buttonElement.appendChild(micIcon);
            this.micIcon = micIcon;
        }
    }
    
    addToInputField() {
        // Create an inline microphone button next to the input field
        if (!document.getElementById('voiceInputContainer')) {
            const container = document.createElement('div');
            container.id = 'voiceInputContainer';
            container.style.cssText = `
                position: relative;
                display: inline-flex;
                align-items: center;
                gap: 8px;
            `;
            
            // Replace the existing input with the container
            const parent = this.inputElement.parentNode;
            parent.insertBefore(container, this.inputElement);
            container.appendChild(this.inputElement);
            
            // Create microphone button
            const micBtn = document.createElement('button');
            micBtn.type = 'button';
            micBtn.className = 'voice-input-btn';
            micBtn.innerHTML = '🎤';
            micBtn.title = 'Voice input - Say airport names like "bangalore to delhi"';
            micBtn.style.cssText = `
                background: var(--bg-tertiary, #21262d);
                color: var(--text-primary, #e6edf3);
                border: 1px solid var(--border-primary, #30363d);
                border-radius: 12px;
                padding: 12px;
                cursor: pointer;
                font-size: 16px;
                transition: all 0.2s ease;
                display: flex;
                align-items: center;
                justify-content: center;
                min-width: 44px;
                height: 44px;
                margin: 0;
            `;
            
            micBtn.addEventListener('click', () => this.toggleRecording());
            container.appendChild(micBtn);
            this.micButton = micBtn;
            
            // Create status element
            const status = document.createElement('div');
            status.id = 'voiceStatus';
            status.style.cssText = `
                position: absolute;
                top: 100%;
                left: 0;
                font-size: 12px;
                padding: 4px 8px;
                border-radius: 4px;
                background: var(--bg-secondary, #161b22);
                border: 1px solid var(--border-primary, #30363d);
                color: var(--text-secondary, #7d8590);
                display: none;
                z-index: 1000;
                white-space: nowrap;
                margin-top: 4px;
            `;
            
            container.appendChild(status);
            this.statusElement = status;
        }
    }
    
    toggleRecording() {
        if (!this.recognition) {
            this.showStatus('Speech recognition not supported in this browser', 'error');
            return;
        }
        
        if (this.isRecording) {
            this.recognition.stop();
            this.showStatus('Stopping...', 'info');
        } else {
            try {
                this.showStatus('Starting microphone...', 'info');
                this.recognition.start();
            } catch (error) {
                console.error('Error starting speech recognition:', error);
                this.showStatus('Could not start speech recognition. Please check microphone permissions.', 'error');
            }
        }
    }
    
    updateButtonState(isRecording) {
        if (this.micButton) {
            if (isRecording) {
                this.micButton.style.background = '#ef4444';
                this.micButton.style.color = 'white';
                this.micButton.innerHTML = '🔴';
                this.micButton.style.animation = 'pulse 1s infinite';
            } else {
                this.micButton.style.background = 'var(--bg-tertiary, #21262d)';
                this.micButton.style.color = 'var(--text-primary, #e6edf3)';
                this.micButton.innerHTML = '🎤';
                this.micButton.style.animation = '';
            }
        }
        
        if (this.micIcon) {
            if (isRecording) {
                this.micIcon.innerHTML = '🔴';
                this.micIcon.style.animation = 'pulse 1s infinite';
            } else {
                this.micIcon.innerHTML = '🎤';
                this.micIcon.style.animation = '';
            }
        }
    }
    
    showStatus(message, type = 'info') {
        if (this.statusElement) {
            this.statusElement.textContent = message;
            this.statusElement.style.display = 'block';
            
            // Set color based on type
            switch(type) {
                case 'success':
                    this.statusElement.style.color = '#22c55e';
                    break;
                case 'error':
                    this.statusElement.style.color = '#ef4444';
                    break;
                case 'info':
                default:
                    this.statusElement.style.color = 'var(--text-secondary, #7d8590)';
            }
        }
        console.log(`Voice status (${type}):`, message);
    }
    
    hideStatus() {
        if (this.statusElement) {
            this.statusElement.style.display = 'none';
        }
    }
    
    convertSpeechToICAO(transcript) {
        const text = transcript.toLowerCase();
        console.log('Processing transcript:', text);
        
        // Common patterns like "Delhi to Dubai", "from London to New York"
        const patterns = [
            /from\s+(.+?)\s+to\s+(.+)/,
            /(.+?)\s+to\s+(.+)/,
            /(.+?)\s+and\s+(.+)/
        ];
        
        let airport1 = null, airport2 = null;
        
        // Try pattern matching first
        for (const pattern of patterns) {
            const match = text.match(pattern);
            if (match && match.length >= 3) {
                airport1 = match[1].trim();
                airport2 = match[2].trim();
                console.log(`Pattern match: "${airport1}" to "${airport2}"`);
                break;
            }
        }
        
        // If pattern matching failed, try to find two airports in the text
        if (!airport1 || !airport2) {
            const foundAirports = [];
            
            // Check for exact matches in airport mapping (longest first)
            const sortedKeys = Object.keys(this.airportMapping).sort((a, b) => b.length - a.length);
            
            for (const airportName of sortedKeys) {
                if (text.includes(airportName) && !foundAirports.some(found => found.name === airportName)) {
                    foundAirports.push({ name: airportName, icao: this.airportMapping[airportName] });
                    console.log(`Found airport: ${airportName} -> ${this.airportMapping[airportName]}`);
                    if (foundAirports.length >= 2) break;
                }
            }
            
            if (foundAirports.length >= 2) {
                console.log(`Direct match: ${foundAirports[0].icao}, ${foundAirports[1].icao}`);
                return foundAirports[0].icao + ',' + foundAirports[1].icao;
            }
        }
        
        // Convert found airport names to ICAO codes
        if (airport1 && airport2) {
            const icao1 = this.findAirportCode(airport1);
            const icao2 = this.findAirportCode(airport2);
            
            if (icao1 && icao2) {
                console.log(`Converted: ${airport1}(${icao1}) to ${airport2}(${icao2})`);
                return icao1 + ',' + icao2;
            }
        }
        
        console.log('No valid airport pair found');
        return null;
    }
    
    findAirportCode(airportName) {
        const name = airportName.toLowerCase().trim();
        
        // Direct match
        if (this.airportMapping[name]) {
            return this.airportMapping[name];
        }
        
        // Try partial matches
        const keys = Object.keys(this.airportMapping);
        
        // Look for keys that start with the given name
        for (const key of keys) {
            if (key.startsWith(name) || name.startsWith(key)) {
                return this.airportMapping[key];
            }
        }
        
        // Look for keys that contain the given name (for multi-word airports)
        for (const key of keys) {
            if (key.includes(name) || name.includes(key)) {
                return this.airportMapping[key];
            }
        }
        
        return null;
    }
    
    // Static method to easily initialize voice integration
    static init(inputElementId, options = {}) {
        const voice = new VoiceIntegration(inputElementId, options.buttonElementId);
        
        if (options.addToInputField !== false) {
            voice.addToInputField();
        }
        
        return voice;
    }
}

// Add pulse animation styles
if (!document.getElementById('voice-integration-styles')) {
    const style = document.createElement('style');
    style.id = 'voice-integration-styles';
    style.textContent = `
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.7; }
            100% { opacity: 1; }
        }
        
        .voice-input-btn:hover {
            background: var(--border-primary, #30363d) !important;
            transform: translateY(-1px);
        }
    `;
    document.head.appendChild(style);
}

// Export for use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = VoiceIntegration;
}
if (typeof window !== 'undefined') {
    window.VoiceIntegration = VoiceIntegration;
}