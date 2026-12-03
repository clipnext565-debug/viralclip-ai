async function processVideo() {
const input = document.getElementById('videoUrl');
const btn = document.getElementById('goBtn');
const progress = document.getElementById('progress');
const error = document.getElementById('error');
const results = document.getElementById('results');
const grid = document.getElementById('clipGrid');

const url = input.value.trim();
error.classList.add('hidden');
results.classList.add('hidden');

if (!url) {
    error.textContent = 'Please paste a YouTube video link first.';
    error.classList.remove('hidden');
    return;
}

btn.disabled = true;
progress.classList.remove('hidden');

document.getElementById('progressTitle').textContent = 'Finding your best moments...';
document.getElementById('progressText').textContent = 'AI is analyzing your video. Please wait.';

try {
    const res = await fetch('/api/process', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url })
    });

    const data = await res.json();

    if (!res.ok || !data.success) {
        throw new Error(data.error || 'Something went wrong.');
    }

    grid.innerHTML = '';

    data.clips.forEach((c, i) => {
        const card = document.createElement('article');
        card.className = 'clip';

        const video = document.createElement('video');
        video.controls = true;
        video.playsInline = true;
        video.src = c.download;

        const body = document.createElement('div');
        body.className = 'clip-body';

        const title = document.createElement('h3');
        title.textContent = `${i + 1}. ${c.title}`;

        const reason = document.createElement('p');
        reason.textContent = c.reason || 'AI selected highlight';

        const link = document.createElement('a');
        link.className = 'download';
        link.href = c.download;
        link.textContent = '↓ Download MP4';
        link.download = '';

        body.append(title, reason, link);
        card.append(video, body);
        grid.append(card);
    });

    document.getElementById('clipCount').textContent = `${data.clips.length} CLIPS`;
    results.classList.remove('hidden');
    results.scrollIntoView({ behavior: 'smooth' });

} catch (e) {
    error.textContent = e.message;
    error.classList.remove('hidden');
} finally {
    progress.classList.add('hidden');
    btn.disabled = false;
}

}
