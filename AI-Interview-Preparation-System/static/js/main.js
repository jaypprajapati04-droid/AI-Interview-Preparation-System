// ========================
// AI Interview Prep System
// Main JavaScript
// ========================

// --- Auto-dismiss flash messages ---
document.addEventListener('DOMContentLoaded', function() {
    // Auto dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.5s ease';
            setTimeout(() => alert.remove(), 500);
        }, 5000);
    });
document.addEventListener('DOMContentLoaded', function() {
    // ... (keep your existing DOMContentLoaded code here) ...

    // Dynamic progress bar width handler (Fixes VS Code CSS Warnings)
    const progressFill = document.getElementById('progressBarFill');
    if (progressFill) {
        const progressVal = progressFill.getAttribute('data-progress');
        progressFill.style.width = progressVal + '%';
    }
});

    // Close button for alerts
    document.querySelectorAll('.alert-close').forEach(btn => {
        btn.addEventListener('click', function() {
            this.parentElement.remove();
        });
    });

    // Role tag selection
    document.querySelectorAll('.role-tag').forEach(tag => {
        tag.addEventListener('click', function() {
            const input = document.getElementById('job_role');
            if (input) {
                input.value = this.textContent.trim();
                document.querySelectorAll('.role-tag').forEach(t => t.classList.remove('active'));
                this.classList.add('active');
            }
        });
    });

    // Character counter for textarea
    const textarea = document.getElementById('userAnswer');
    const charCount = document.getElementById('charCount');
    if (textarea && charCount) {
        textarea.addEventListener('input', function() {
            const count = this.value.length;
            charCount.textContent = `${count} characters`;
            if (count < 50) {
                charCount.style.color = '#ef476f';
            } else if (count < 200) {
                charCount.style.color = '#ffd166';
            } else {
                charCount.style.color = '#06d6a0';
            }
        });
    }

    // Initialize timer if on interview page
    initTimer();

    // Load chart if on dashboard
    loadChart();
});


// --- Timer ---
let timerSeconds = 0;
let timerInterval = null;

function initTimer() {
    const timerDisplay = document.getElementById('timerDisplay');
    if (timerDisplay) {
        timerSeconds = 0;
        timerInterval = setInterval(() => {
            timerSeconds++;
            const mins = Math.floor(timerSeconds / 60).toString().padStart(2, '0');
            const secs = (timerSeconds % 60).toString().padStart(2, '0');
            timerDisplay.textContent = `${mins}:${secs}`;
        }, 1000);
    }
}


// --- Submit Answer ---
function submitAnswer(event) {
    event.preventDefault();

    const answer = document.getElementById('userAnswer').value.trim();

    if (!answer) {
        alert('Please write your answer before submitting!');
        return;
    }

    if (answer.length < 10) {
        if (!confirm('Your answer is very short. Submit anyway?')) {
            return;
        }
    }

    // Show loading
    showLoading('Evaluating your answer with AI... ✨');

    // Stop timer
    if (timerInterval) {
        clearInterval(timerInterval);
    }

    // Send answer to server
    fetch('/submit-answer', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: `answer=${encodeURIComponent(answer)}`
    })
    .then(response => response.json())
    .then(feedback => {
        hideLoading();
        showFeedback(feedback);
    })
    .catch(error => {
        hideLoading();
        console.error('Error:', error);
        alert('Error submitting answer. Please try again.');
    });
}


// --- Show Feedback Modal ---
function showFeedback(feedback) {
    const modal = document.getElementById('feedbackModal');
    if (!modal) return;

    // Score
    const scoreCircle = document.getElementById('feedbackScore');
    scoreCircle.textContent = `${feedback.score}/10`;
    scoreCircle.className = 'score-circle ';
    if (feedback.score >= 7) scoreCircle.classList.add('score-high');
    else if (feedback.score >= 4) scoreCircle.classList.add('score-medium');
    else scoreCircle.classList.add('score-low');

    // Score label
    const scoreLabel = document.getElementById('scoreLabel');
    if (feedback.score >= 8) scoreLabel.textContent = '🌟 Excellent!';
    else if (feedback.score >= 6) scoreLabel.textContent = '👍 Good Job!';
    else if (feedback.score >= 4) scoreLabel.textContent = '💪 Keep Improving!';
    else scoreLabel.textContent = '📚 Needs More Work';

    // Strengths
    const strengthsList = document.getElementById('strengthsList');
    strengthsList.innerHTML = '';
    if (feedback.strengths) {
        feedback.strengths.forEach(s => {
            const li = document.createElement('li');
            li.textContent = s;
            strengthsList.appendChild(li);
        });
    }

    // Weaknesses
    const weaknessesList = document.getElementById('weaknessesList');
    weaknessesList.innerHTML = '';
    if (feedback.weaknesses) {
        feedback.weaknesses.forEach(w => {
            const li = document.createElement('li');
            li.textContent = w;
            weaknessesList.appendChild(li);
        });
    }

    // Ideal Answer
    const idealAnswer = document.getElementById('idealAnswer');
    idealAnswer.textContent = feedback.ideal_answer || 'N/A';

    // Tips
    const tipsList = document.getElementById('tipsList');
    tipsList.innerHTML = '';
    if (feedback.tips) {
        feedback.tips.forEach(t => {
            const li = document.createElement('li');
            li.textContent = t;
            tipsList.appendChild(li);
        });
    }

    // Update next button
    const nextBtn = document.getElementById('nextBtn');
    if (feedback.is_last) {
        nextBtn.textContent = '📊 View Results';
        nextBtn.onclick = () => window.location.href = '/result';
    } else {
        nextBtn.textContent = 'Next Question ➡️';
        nextBtn.onclick = () => window.location.href = '/interview';
    }

    // Show modal
    modal.classList.add('active');
}


// --- Close Feedback Modal ---
function closeFeedback() {
    const modal = document.getElementById('feedbackModal');
    if (modal) {
        modal.classList.remove('active');
    }
}


// --- Loading Functions ---
function showLoading(text) {
    const overlay = document.getElementById('loadingOverlay');
    const loadingText = document.getElementById('loadingText');
    if (overlay) {
        if (loadingText) loadingText.textContent = text || 'Loading...';
        overlay.classList.add('active');
    }
}

function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.classList.remove('active');
    }
}


// --- Load Chart (Dashboard) ---
function loadChart() {
    const chartCanvas = document.getElementById('progressChart');
    if (!chartCanvas) return;

    fetch('/api/chart-data')
    .then(response => response.json())
    .then(data => {
        if (data.labels.length === 0) {
            document.getElementById('chartContainer').innerHTML =
                '<p style="text-align:center;padding:40px;color:#6c757d;">No interview data yet. Start your first interview!</p>';
            return;
        }

        const ctx = chartCanvas.getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [{
                    label: 'Score (%)',
                    data: data.scores,
                    borderColor: '#4361ee',
                    backgroundColor: 'rgba(67, 97, 238, 0.1)',
                    fill: true,
                    tension: 0.4,
                    pointBackgroundColor: '#4361ee',
                    pointRadius: 6,
                    pointHoverRadius: 8,
                    borderWidth: 3
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            afterLabel: function(context) {
                                return 'Role: ' + data.roles[context.dataIndex];
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100,
                        ticks: {
                            callback: function(value) {
                                return value + '%';
                            }
                        }
                    }
                }
            }
        });
    })
    .catch(error => console.error('Chart error:', error));
}


// --- Form Loading State ---
function showFormLoading(btn) {
    btn.disabled = true;
    btn.dataset.originalText = btn.textContent;
    btn.textContent = '⏳ Starting Interview...';
    showLoading('Generating questions with AI... 🤖');
    return true;
}