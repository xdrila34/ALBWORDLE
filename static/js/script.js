// static/js/script.js - Vanilla JS for game logic

document.addEventListener('DOMContentLoaded', () => {
    const grid = document.getElementById('grid');
    const keyboard = document.getElementById('keyboard');
    const message = document.getElementById('message');
    let currentRow = 0;
    let currentCol = 0;
    const rows = 6;
    const cols = 5;
    let gameOver = false;
    let guesses = Array(rows).fill().map(() => Array(cols).fill(''));
    const keyMap = {}; // To update keyboard colors

    // Create grid
    for (let i = 0; i < rows; i++) {
        const row = document.createElement('div');
        row.classList.add('row');
        for (let j = 0; j < cols; j++) {
            const cell = document.createElement('div');
            cell.classList.add('cell');
            row.appendChild(cell);
        }
        grid.appendChild(row);
    }

    // Keyboard layout with Albanian letters
    const keyboardLayout = [
        ['Q', 'W', 'E', 'Ë', 'R', 'T', 'Y', 'U', 'I', 'O', 'P'],
        ['A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', 'Ç'],
        ['Z', 'X', 'C', 'V', 'B', 'N', 'M', 'BACK', 'ENTER']
    ];

    keyboardLayout.forEach(keys => {
        const keyRow = document.createElement('div');
        keyRow.classList.add('key-row');
        keys.forEach(key => {
            const btn = document.createElement('button');
            btn.classList.add('key');
            btn.textContent = key === 'BACK' ? '←' : key === 'ENTER' ? 'ENTER' : key;
            if (key === 'BACK' || key === 'ENTER') btn.classList.add('wide');
            btn.addEventListener('click', () => handleKey(key));
            keyRow.appendChild(btn);
            if (key !== 'BACK' && key !== 'ENTER') keyMap[key] = btn;
        });
        keyboard.appendChild(keyRow);
    });

    // Handle physical keyboard input
    document.addEventListener('keydown', e => {
        if (gameOver) return;
        const key = e.key.toUpperCase();
        if (key === 'ENTER') handleKey('ENTER');
        else if (key === 'BACKSPACE') handleKey('BACK');
        else if (key.length === 1 && /[A-ZËÇ]/.test(key)) handleKey(key); // Allow A-Z, Ë, Ç
    });

    function handleKey(key) {
        if (gameOver) return;
        if (key === 'ENTER') {
            if (currentCol === cols) submitGuess();
        } else if (key === 'BACK') {
            if (currentCol > 0) {
                currentCol--;
                updateCell(currentRow, currentCol, '');
            }
        } else {
            if (currentCol < cols) {
                updateCell(currentRow, currentCol, key);
                currentCol++;
            }
        }
    }

    function updateCell(row, col, letter) {
        const cell = grid.children[row].children[col];
        cell.textContent = letter;
        guesses[row][col] = letter;
    }

    async function submitGuess() {
        const guess = guesses[currentRow].join('');
        try {
            const res = await fetch('/guess', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ guess })
            });
            if (!res.ok) {
                const data = await res.json();
                alert(data.error);
                return;
            }
            const data = await res.json();
            displayFeedback(data.feedback);
            updateKeyboard(data.feedback, guess);
            if (data.won) {
                message.textContent = 'Fitove! Fjala ishte: ' + data.secret;
                gameOver = true;
            } else if (data.lost) {
                message.textContent = 'Humbët! Fjala ishte: ' + data.secret;
                gameOver = true;
            } else {
                currentRow++;
                currentCol = 0;
            }
        } catch (err) {
            console.error(err);
        }
    }

    function displayFeedback(feedback) {
        feedback.forEach((color, i) => {
            const cell = grid.children[currentRow].children[i];
            cell.classList.add(color);
            cell.classList.add('flip'); // Animation
        });
    }

    function updateKeyboard(feedback, guess) {
        for (let i = 0; i < cols; i++) {
            const letter = guess[i];
            const btn = keyMap[letter];
            if (!btn) continue;
            if (feedback[i] === 'green') {
                btn.classList.add('green');
            } else if (feedback[i] === 'yellow' && !btn.classList.contains('green')) {
                btn.classList.add('yellow');
            } else if (feedback[i] === 'gray' && !btn.classList.contains('green') && !btn.classList.contains('yellow')) {
                btn.classList.add('gray');
            }
        }
    }
});