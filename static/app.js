let ws;
const logContainer = document.getElementById('log');
const startBtn = document.getElementById('start-btn');
const micBtn = document.getElementById('mic-btn');
const textInput = document.getElementById('text-input');
const connStatus = document.getElementById('conn-status');

// State display elements
const stateA = document.getElementById('state-a');
const stateB = document.getElementById('state-b');

function addLog(message, type = 'assistant') {
    const div = document.createElement('div');
    div.className = `log-entry ${type}`;
    div.textContent = `${new Date().toLocaleTimeString()} [${type.toUpperCase()}] ${message}`;
    logContainer.appendChild(div);
    logContainer.scrollTop = logContainer.scrollHeight;
}

function updateStateDisplay(state) {
    document.getElementById('state-op').textContent = state.operation.toUpperCase();
    stateA.textContent = state.a !== null ? state.a : '-';
    stateB.textContent = state.b !== null ? state.b : '-';
}

startBtn.onclick = () => {
    if (ws) {
        ws.close();
        return;
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    ws = new WebSocket(`${protocol}//${window.location.host}/ws`);

    ws.onopen = async () => {
        await initAudio(); // Initialize audio context immediately on user click
        connStatus.textContent = 'Connected';
        connStatus.classList.add('connected');
        startBtn.textContent = 'Disconnect Session';
        textInput.disabled = false;
        micBtn.disabled = false;
        addLog('Connected to backend relay', 'system');
    };

    ws.onclose = () => {
        connStatus.textContent = 'Disconnected';
        connStatus.classList.remove('connected');
        startBtn.textContent = 'Connect Session';
        textInput.disabled = true;
        micBtn.disabled = true;
        ws = null;
        addLog('Disconnected', 'system');
    };

    ws.onmessage = (e) => {
        const event = JSON.parse(e.data);
        
        // Handle standard Realtime API events
        if (event.type === 'response.text.delta') {
            // Streaming text response (optional handling)
        } 
        else if (event.type === 'response.text.done') {
            addLog(event.text, 'assistant');
        }
        else if (event.type === 'response.audio_transcript.done') {
            addLog(event.transcript, 'assistant');
        }
        else if (event.type === 'response.function_call_arguments.done') {
            addLog(`Calling ${event.name} with ${event.arguments}`, 'tool');
        }
        else if (event.type === 'conversation.item.create' && event.item.type === 'function_call_output') {
            addLog(`Tool result: ${event.item.output}`, 'tool');
            // Check if we need to update state UI (backend handles state, but we could infer it)
        }
        else if (event.type === 'response.audio.delta') {
            playAudio(event.delta);
        }
        else if (event.type === 'response.audio.done') {
            addLog("(Audio response finished)", "system");
        }
        else if (event.type === 'state_update') {
            updateStateDisplay(event.state);
        }
        else if (event.type === 'error') {
            const msg = event.error?.message || event.message || JSON.stringify(event);
            addLog(`Error: ${msg}`, 'error');
        }
    };
};

textInput.onkeypress = (e) => {
    if (e.key === 'Enter' && textInput.value.trim() !== '') {
        const text = textInput.value;
        addLog(text, 'user');

        // Switch session to TEXT ONLY before sending message
        ws.send(JSON.stringify({
            type: "session.update",
            session: { modalities: ["text"] }
        }));

        // Send message
        const event = {
            type: "conversation.item.create",
            item: {
                type: "message",
                role: "user",
                content: [{ type: "input_text", text: text }]
            }
        };
        ws.send(jsonStr(event));
        ws.send(jsonStr({ type: "response.create" }));
        
        textInput.value = '';
    }
};

function jsonStr(obj) {
    return JSON.stringify(obj);
}

// Audio State
let isRecording = false;
let audioContext;
let processor;
let stream;
let nextStartTime = 0; // Tracks when the next chunk should start playing

async function initAudio() {
    audioContext = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 24000 });
}

async function startRecording() {
    if (!audioContext) await initAudio();
    if (audioContext.state === 'suspended') await audioContext.resume();

    // Switch session to TEXT + AUDIO for voice mode
    ws.send(JSON.stringify({
        type: "session.update",
        session: { modalities: ["text", "audio"] }
    }));

    stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const source = audioContext.createMediaStreamSource(stream);
    processor = audioContext.createScriptProcessor(4096, 1, 1);

    source.connect(processor);
    processor.connect(audioContext.destination);

    processor.onaudioprocess = (e) => {
        if (!isRecording) return;
        const inputData = e.inputBuffer.getChannelData(0);
        const pcm16 = floatTo16BitPCM(inputData);
        const base64 = btoa(String.fromCharCode(...new Uint8Array(pcm16.buffer)));
        
        ws.send(JSON.stringify({
            type: 'input_audio_buffer.append',
            audio: base64
        }));
    };

    micBtn.classList.add('mic-active');
    micBtn.textContent = "Stop";
    isRecording = true;
    addLog("Microphone active. Talk now!", "system");
}

function stopRecording() {
    isRecording = false;
    if (stream) stream.getTracks().forEach(t => t.stop());
    if (processor) processor.disconnect();
    micBtn.classList.remove('mic-active');
    micBtn.textContent = "Mic";
    addLog("Microphone stopped.", "system");
    
    ws.send(JSON.stringify({ type: 'input_audio_buffer.commit' }));
    ws.send(JSON.stringify({ type: 'response.create' }));
}

micBtn.onclick = () => {
    if (!isRecording) startRecording();
    else stopRecording();
};

function floatTo16BitPCM(input) {
    const output = new Int16Array(input.length);
    for (let i = 0; i < input.length; i++) {
        const s = Math.max(-1, Math.min(1, input[i]));
        output[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
    }
    return output;
}

async function playAudio(base64Audio) {
    try {
        if (!audioContext) await initAudio();
        if (audioContext.state === 'suspended') await audioContext.resume();

        const binary = atob(base64Audio);
        const bytes = new Uint8Array(binary.length);
        for (let i = 0; i < binary.length; i++) {
            bytes[i] = binary.charCodeAt(i);
        }
        const buffer = new Int16Array(bytes.buffer);
        
        // Safety check
        if (buffer.length === 0) return;

        const floatBuffer = new Float32Array(buffer.length);
        for (let i = 0; i < buffer.length; i++) {
            floatBuffer[i] = buffer[i] / 32768;
        }

        const audioBuffer = audioContext.createBuffer(1, floatBuffer.length, 24000);
        audioBuffer.getChannelData(0).set(floatBuffer);
        const source = audioContext.createBufferSource();
        source.buffer = audioBuffer;
        source.connect(audioContext.destination);

        const currentTime = audioContext.currentTime;
        if (nextStartTime < currentTime) {
            nextStartTime = currentTime;
        }
        
        source.start(nextStartTime);
        nextStartTime += audioBuffer.duration;
    } catch (e) {
        console.error("Error playing audio chunk:", e);
    }
}
