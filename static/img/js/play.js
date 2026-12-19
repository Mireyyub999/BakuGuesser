// =====================================================
//  TIMEGUESSER - game logic (used by Play, Daily pages)
// =====================================================
const $ = (id) => document.getElementById(id);

// ---------- map ----------
const MAP_START = { center: [40.3950, 49.8670], zoom: 11 };   // Bakı
const map = L.map('map-box', { worldCopyJump: true }).setView(MAP_START.center, MAP_START.zoom);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18,
    attribution: '&copy; OpenStreetMap contributors'
}).addTo(map);

let guessMarker = null;      // the player's pin
let resultLayers = [];       // true-location marker + line (removed each round)

map.on('click', function (e) {
    if (roundLocked || rounds.length === 0) return;   // no pin before start / after guessing
    if (guessMarker) guessMarker.setLatLng(e.latlng);
    else guessMarker = L.marker(e.latlng).addTo(map);
    $('status-text').textContent = 'Press GUESS to submit';
});

// ---------- game state ----------
let rounds = [];
let currentRound = 0;
let totalScore = 0;
let roundLocked = false;     // true after a guess, until "Next round"
let gameMode = 'random';     // 'random' or 'daily'
let gameDate = null;         // YYYY-MM-DD for daily / archive
let timeLimit = 0;           // seconds per round, 0 = no timer (set by Play.Html)
let timerId = null;
let roundResults = [];

// ---------- timer ----------
function stopTimer() {
    if (timerId) { clearInterval(timerId); timerId = null; }
}

function renderTimer(left) {
    const m = String(Math.floor(left / 60)).padStart(2, '0');
    const s = String(left % 60).padStart(2, '0');
    $('gameTimer').textContent = `${m}:${s}`;
}

function startRoundTimer() {
    stopTimer();
    const el = $('gameTimer');
    if (!el) return;
    if (!timeLimit) { el.style.display = 'none'; return; }

    let left = timeLimit;
    el.style.display = 'block';
    renderTimer(left);
    timerId = setInterval(() => {
        left--;
        renderTimer(Math.max(left, 0));
        if (left <= 0) {
            stopTimer();
            if (!roundLocked) submitGuess(true);   // time is up
        }
    }, 1000);
}

// ---------- start / rounds ----------
async function startGame(mode = 'random', date = null) {
    gameMode = mode;
    gameDate = date;
    const url = mode === 'daily'
        ? (date ? `/api/daily/${date}` : '/api/daily')
        : '/api/rounds?count=5';

    try {
        const res = await fetch(url);
        const data = await res.json();
        if (!res.ok) {
            $('status-text').textContent = data.error || 'Could not load the game';
            return;
        }
        if (!data.rounds || data.rounds.length === 0) {
            $('status-text').textContent = 'No photos in the database yet.';
            return;
        }
        rounds = data.rounds;
    } catch (err) {
        $('status-text').textContent = 'Could not reach the server';
        return;
    }
    currentRound = 0;
    totalScore = 0;
    roundResults = [];
    const finish = $('finish-screen');
    if (finish) { finish.classList.remove('visible'); finish.setAttribute('aria-hidden', 'true'); }
    const gameMain = document.querySelector('.game-main');
    if (gameMain) gameMain.style.display = '';
    const header = document.querySelector('header');
    if (header) header.style.display = '';
    showRound();
}

function clearRoundLayers() {
    resultLayers.forEach((l) => map.removeLayer(l));
    resultLayers = [];
    if (guessMarker) { map.removeLayer(guessMarker); guessMarker = null; }
}

function showRound() {
    clearRoundLayers();
    roundLocked = false;
    map.setView(MAP_START.center, MAP_START.zoom);
    if (typeof map.invalidateSize === 'function') map.invalidateSize();

    $('game-photo').src = rounds[currentRound].image_url;
    $('round-num').textContent = `${currentRound + 1}/${rounds.length}`;
    $('score-num').textContent = totalScore;
    $('status-text').textContent = 'Place your pin on the map';
    $('guess-btn').textContent = 'Guess';
    $('guess-btn').disabled = false;
    $('guess-btn').onclick = onGuessButton;
    startRoundTimer();
}

function onGuessButton() {
    if (roundLocked) return nextRound();     // after a guess the button means "next"
    submitGuess(false);
}

async function submitGuess(timeUp) {
    if (roundLocked || rounds.length === 0) return;

    const pos = guessMarker ? guessMarker.getLatLng() : null;
    if (!pos && !timeUp) {
        $('status-text').textContent = 'Click the map first to place your pin';
        return;
    }

    stopTimer();
    roundLocked = true;                      // blocks double submits
    $('guess-btn').disabled = true;

    const payload = {
        photo_id: rounds[currentRound].id,
        year: parseInt($('year-range').value, 10)
    };
    if (pos) {
        payload.lat = pos.lat;
        payload.lng = ((pos.lng + 540) % 360) - 180;   // wrap if the map was scrolled around the globe
    } else {
        payload.skip = true;
    }

    let r;
    try {
        const res = await fetch('/api/guess', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        r = await res.json();
        if (!res.ok) throw new Error(r.error || 'Error');
    } catch (err) {
        roundLocked = false;                 // let the player try again
        $('status-text').textContent = 'Something went wrong, try again';
        $('guess-btn').disabled = false;
        return;
    }

    totalScore += r.score;
    roundResults.push({ score: r.score, yearScore: r.year_score, locationScore: r.location_score, year: r.true_year, place: r.place_name || 'Unknown location', distance: r.distance_km });
    $('score-num').textContent = totalScore;

    const truth = L.latLng(r.true_lat, r.true_lng);
    const trueMarker = L.circleMarker(truth, {
        radius: 9, color: '#1b7f3b', fillColor: '#2ecc71', fillOpacity: 1
    }).addTo(map);
    resultLayers.push(trueMarker);

    const place = r.place_name ? `${r.place_name}, ` : '';
    if (pos) {
        const line = L.polyline([pos, truth], { color: '#D34737', dashArray: '6 6' }).addTo(map);
        resultLayers.push(line);
        map.fitBounds(L.latLngBounds([pos, truth]).pad(0.4));
        $('status-text').textContent =
            `${place}${r.true_year} · ${r.distance_km} km away, ${r.year_diff} yr off · +${r.score} pts`;
    } else {
        map.setView(truth, 13);
        $('status-text').textContent = `Time is up! It was ${place}${r.true_year} · +0 pts`;
    }

    const last = currentRound === rounds.length - 1;
    $('guess-btn').textContent = last ? 'Finish' : 'Next round';
    $('guess-btn').disabled = false;
}

function nextRound() {
    if (currentRound < rounds.length - 1) {
        currentRound++;
        showRound();
    } else {
        endGame();
    }
}

function endGame() {
    stopTimer();
    clearRoundLayers();
    const screen = $('finish-screen');
    const gameMain = document.querySelector('.game-main');
    const header = document.querySelector('header');
    if (gameMain) gameMain.style.display = 'none';
    if (header) header.style.display = 'none';
    if (screen) {
        $('finish-score').textContent = Number(totalScore).toLocaleString('en-US').replace(/,/g, '.');
        $('finish-subtitle').textContent = gameMode === 'daily'
            ? 'Daily challenge completed!'
            : 'Game completed!';
        $('finish-details').hidden = true;
        $('finish-details').innerHTML = '';
        screen.classList.add('visible');
        screen.setAttribute('aria-hidden', 'false');
    }
}

function finishPlayAgain() {
    const screen = $('finish-screen');
    if (screen) { screen.classList.remove('visible'); screen.setAttribute('aria-hidden', 'true'); }
    const gameMain = document.querySelector('.game-main');
    if (gameMain) gameMain.style.display = '';
    const header = document.querySelector('header');
    if (header) header.style.display = '';
    if (gameMode === 'daily') startGame('daily', gameDate);
    else startGame('random');
}

function finishNewGame() {
    if (gameMode === 'daily') window.location.href = '/Play.Html';
    else finishPlayAgain();
}

function finishStats() {
    const box = $('finish-details');
    if (!box) return;
    box.hidden = !box.hidden;
    box.innerHTML = '<strong>Game statistics</strong><br>Rounds played: ' + roundResults.length +
        '<br>Average score: ' + (roundResults.length ? Math.round(totalScore / roundResults.length).toLocaleString('en-US') : 0) +
        '<br>Maximum possible: ' + (rounds.length * 10000).toLocaleString('en-US');
}

function finishBreakdown() {
    const box = $('finish-details');
    if (!box) return;
    box.hidden = !box.hidden;
    box.innerHTML = '<strong>Round breakdown</strong><br>' + roundResults.map((r, i) =>
        'Round ' + (i + 1) + ': +' + Number(r.score).toLocaleString('en-US') +
        ' points · ' + r.place + ' · ' + r.year
    ).join('<br>');
}

async function finishShare() {
    const scoreText = Number(totalScore).toLocaleString('en-US').replace(/,/g, '.') + ' / 50.000';
    const shareText = 'I scored ' + scoreText + ' in TimeGuessr!';
    try {
        if (navigator.share) await navigator.share({ title: 'TimeGuessr results', text: shareText });
        else if (navigator.clipboard && navigator.clipboard.writeText) {
            await navigator.clipboard.writeText(shareText);
            $('finish-subtitle').textContent = 'Results copied! ' + scoreText;
        } else {
            window.prompt('Copy your result:', shareText);
        }
    } catch (e) {
        // Share dialog was cancelled; keep the results screen open.
    }
}
