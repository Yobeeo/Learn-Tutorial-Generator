// ---- Wizard logic ----
const wizardData = {};

function getVal(id) {
    const el = document.getElementById(id);
    return el ? el.value : '';
}

function nextStep(stepNum, data) {
    Object.assign(wizardData, data);
    document.querySelector(`.step[data-step="${stepNum}"]`).style.display = 'none';

    if (stepNum >= 7) {
        showSummary();
    } else {
        const nextStepNum = stepNum + 1;
        document.querySelector(`.step[data-step="${nextStepNum}"]`).style.display = 'block';
        const nextInput = document.querySelector(`.step[data-step="${nextStepNum}"] input, .step[data-step="${nextStepNum}"] textarea, .step[data-step="${nextStepNum}"] select`);
        if (nextInput) nextInput.focus();
    }
    updateDots(stepNum >= 7 ? 7 : stepNum + 1);
}

function updateDots(activeStep) {
    document.querySelectorAll('.wizard-steps .dot').forEach((dot, i) => {
        dot.className = 'dot';
        if (i + 1 < activeStep) dot.classList.add('done');
        else if (i + 1 === activeStep) dot.classList.add('active');
        if (activeStep > 7) dot.classList.add('done');
    });
}

function showSummary() {
    const container = document.getElementById('summary-content');
    const labels = {
        topic: '想学什么', why_learning: '为什么学', level: '当前水平',
        goal: '学习目标', os: '操作系统', dev_tools: '开发工具',
        hours_per_day: '每天时间', learning_style: '学习方式', project_idea: '想做的项目'
    };
    const levelNames = {
        absolute_beginner: '完全零基础', some_coding: '有一点基础',
        one_language: '熟悉至少一门语言', experienced: '有项目经验', expert: '专家级'
    };
    const devToolNames = { none: '还没装任何东西', has_runtime: '装了运行时', has_full_env: '完整开发环境' };
    const styleNames = { understand_first: '先理解原理', practice_first: '先跑起来', follow_along: '跟着节奏走' };

    let html = '<dl style="margin: 1rem 0;">';
    for (const [key, val] of Object.entries(wizardData)) {
        if (!val) continue;
        let display = val;
        if (key === 'level') display = levelNames[val] || val;
        if (key === 'dev_tools') display = devToolNames[val] || val;
        if (key === 'learning_style') display = styleNames[val] || val;
        html += `<dt style="font-weight:600;margin-top:0.5rem;">${labels[key] || key}</dt><dd style="color:#656d76;">${display}</dd>`;
    }
    html += '</dl>';
    container.innerHTML = html;
    document.querySelector('.step[data-step="summary"]').style.display = 'block';
    updateDots(7);
}

async function submitWizard() {
    try {
        const resp = await fetch('/api/tutorial', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(wizardData),
        });
        const { tutorial_id } = await resp.json();
        window.location.href = `/tutorial/${tutorial_id}`;
    } catch (e) {
        alert('创建教程失败：' + e.message);
    }
}

// ---- Tutorial page (tutorial.html) logic ----
function initTutorialPage() {
    // Diagnostic: confirm JS executed
    const diag = document.getElementById('js-diag');
    if (diag) { diag.textContent = '⬤ JS 已执行 — 正在连接生成服务…'; diag.style.color = '#1a7f37'; }

    if (!document.getElementById('tutorial-page')) return;
    startSSE();
    // If chapters already completed (page reload after generation), auto-load first one
    var firstCompleted = document.querySelector('.sidebar a.completed');
    if (firstCompleted) firstCompleted.click();
}

function loadFirstChapter() {
    const firstLink = document.querySelector('.sidebar a.completed, .sidebar a');
    if (firstLink) firstLink.click();
}

function loadChapter(tutorialId, chapterFile, element) {
    document.querySelectorAll('.sidebar a').forEach(a => a.classList.remove('active'));
    element.classList.add('active');

    var status = element.dataset.status || 'pending';
    var title = (element.querySelector('.chapter-title') || {}).textContent || '';
    var contentEl = document.getElementById('chapter-content');

    // If chapter not completed, show status message
    if (status !== 'completed') {
        var messages = {
            'generating': '本章正在生成中，请稍候…<br><small>AI 正在搜集资料并撰写内容，完成后左侧会出现 ✅ 标记</small>',
            'pending': '本章尚未开始生成。<br><small>请耐心等待，系统将按顺序逐章生成。当前进度见下方状态栏。</small>',
            'failed': '本章生成失败，将在稍后自动重试。<br><small>如果持续失败，请刷新页面重新触发生成。</small>'
        };
        contentEl.innerHTML = '<div class="wizard-card" style="text-align:center;padding:2rem;">' +
            '<h3>' + title + '</h3>' +
            '<p style="color:#656d76;margin-top:1rem;">' + (messages[status] || '本章尚未就绪') + '</p>' +
            '</div>';
        return false;
    }

    fetch(`/api/chapter/${tutorialId}/${chapterFile}`)
        .then(function(r) { return r.json(); })
        .then(function(data) {
            if (data.content) {
                contentEl.innerHTML = marked.parse(data.content);
                hljs.highlightAll();
            } else {
                contentEl.innerHTML = '<div class="wizard-card" style="text-align:center;padding:2rem;">' +
                    '<h3>' + title + '</h3>' +
                    '<p style="color:#656d76;margin-top:1rem;">内容加载失败，请稍后重试。</p>' +
                    '</div>';
            }
        })
        .catch(function() {
            contentEl.innerHTML = '<div class="wizard-card" style="text-align:center;padding:2rem;">' +
                '<h3>' + title + '</h3>' +
                '<p style="color:#cf222e;margin-top:1rem;">加载失败，请检查服务是否在运行。</p>' +
                '</div>';
        });

    return false;
}

// ---- Timer ----
let genStartTime = null;

function startTimer() {
    genStartTime = Date.now();
    updateTimer();
    window._genTimerId = setInterval(updateTimer, 1000);
}

function stopTimer() {
    if (window._genTimerId) {
        clearInterval(window._genTimerId);
        window._genTimerId = null;
    }
}

function updateTimer() {
    const el = document.getElementById('gen-timer');
    if (!el || !genStartTime) return;
    const secs = Math.floor((Date.now() - genStartTime) / 1000);
    const mins = Math.floor(secs / 60);
    el.textContent = `${mins}:${String(secs % 60).padStart(2, '0')}`;
}

function setGenPhase(phase) {
    const phases = ['outline', 'search', 'writing', 'done'];
    phases.forEach(p => {
        const step = document.querySelector(`[data-gen-step="${p}"]`);
        if (!step) return;
        if (phases.indexOf(p) <= phases.indexOf(phase)) {
            step.classList.add('active');
        }
        if (p === phase) step.classList.add('current');
    });
    const labels = { outline: '规划中', search: '搜集资料中', writing: '撰写中', done: '完成' };
    const phaseLabel = document.getElementById('gen-phase');
    if (phaseLabel) phaseLabel.textContent = labels[phase] || phase;
}

// ---- SSE ----
let genFinished = false;
let genEventCount = 0;

function genLog(msg, cls) {
    cls = cls || 'info';
    const body = document.getElementById('gen-log-body');
    if (!body) return;
    const now = new Date();
    const time = now.toTimeString().slice(0, 8);
    const line = document.createElement('div');
    line.className = 'log-line';
    line.innerHTML = `<span class="log-time">${time}</span><span class="log-${cls}">${msg}</span>`;
    body.appendChild(line);
    body.scrollTop = body.scrollHeight;
}

function startSSE() {
    const tutorialId = document.getElementById('tutorial-page').dataset.tutorialId;
    const totalChapters = parseInt(document.getElementById('tutorial-page').dataset.totalChapters) || 0;

    const genCard = document.getElementById('generation-card');
    const genFill = document.getElementById('gen-progress-fill');
    const statusText = document.getElementById('status-text');
    const genHint = document.getElementById('gen-hint');
    const progressFill = document.getElementById('progress-fill');

    if (genCard) startTimer();
    genFinished = false;
    genEventCount = 0;

    genLog('正在建立 SSE 连接…', 'info');
    const evtSource = new EventSource(`/api/tutorial/${tutorialId}/generate`);

    evtSource.onopen = () => {
        genLog('SSE 连接已建立，等待服务端事件…', 'info');
    };

    evtSource.addEventListener('outline_start', () => {
        genEventCount++;
        genLog('收到: outline_start — 开始规划学习大纲', 'event');
        if (statusText) statusText.textContent = '正在分析你的需求，设计最优学习路径…';
        setGenPhase('outline');
        if (genFill) genFill.style.width = '3%';
        if (progressFill) progressFill.style.width = '3%';
    });

    evtSource.addEventListener('outline_complete', (e) => {
        genEventCount++;
        const data = JSON.parse(e.data);
        genLog(`收到: outline_complete — 已规划 ${data.chapters.length} 章`, 'event');
        if (statusText) statusText.textContent = `已规划 ${data.chapters.length} 章，开始搜集资料并逐章撰写…`;
        if (genFill) genFill.style.width = '5%';
        document.getElementById('tutorial-page').dataset.totalChapters = data.chapters.length;
        setGenPhase('search');
        genLog('1.5s 后将刷新页面以加载章节导航…', 'warn');
        setTimeout(() => location.reload(), 1500);
    });

    evtSource.addEventListener('chapter_start', (e) => {
        genEventCount++;
        const data = JSON.parse(e.data);
        genLog(`收到: chapter_start — 第${data.chapter}/${data.total}章：${data.title}`, 'event');
        if (statusText) statusText.textContent = `正在撰写第 ${data.chapter}/${data.total} 章：${data.title}…`;
        setGenPhase('writing');
        const chapterPct = Math.round(5 + (data.chapter / data.total) * 90);
        if (genFill) genFill.style.width = chapterPct + '%';
        if (progressFill) progressFill.style.width = chapterPct + '%';
        updateSidebarStatus(data.chapter, 'generating');
    });

    evtSource.addEventListener('content_delta', () => {
        genEventCount++;
        if (genEventCount % 20 === 1) {
            genLog(`收到: content_delta × ${genEventCount} (写作中…)`, 'info');
        }
        if (genHint) genHint.textContent = 'AI 正在逐段撰写中…';
    });

    evtSource.addEventListener('chapter_complete', (e) => {
        genEventCount++;
        const data = JSON.parse(e.data);
        genLog(`收到: chapter_complete — 第${data.chapter}章已写入文件`, 'event');
        updateSidebarStatus(data.chapter, 'completed');
        const chNum = data.chapter;
        if (genHint) genHint.innerHTML = `<strong>第 ${chNum} 章已生成！</strong> 点击左侧 <span style="color:var(--color-accent)">第 ${chNum} 章</span> 开始阅读。剩余章节继续生成中…`;
    });

    evtSource.addEventListener('all_complete', () => {
        if (genFinished) return;
        genFinished = true;
        genLog('收到: all_complete — 全部章节生成完毕！', 'event');
        stopTimer();
        setGenPhase('done');
        if (statusText) statusText.textContent = '全部章节生成完毕！点击左侧章节开始学习。';
        if (genFill) genFill.style.width = '100%';
        if (progressFill) progressFill.style.width = '100%';
        if (genHint) genHint.textContent = '教程已就绪，祝学习愉快！';
        evtSource.close();
        genLog('2s 后自动刷新页面…', 'warn');
        setTimeout(() => location.reload(), 2000);
    });

    evtSource.addEventListener('chapter_error', (e) => {
        const data = JSON.parse(e.data);
        genLog(`警告: ${data.msg}，跳过此章继续…`, 'warn');
        updateSidebarStatus(data.chapter, 'failed');
        if (genHint) genHint.textContent = `第 ${data.chapter} 章生成失败，已跳过，继续下一章…`;
    });

    evtSource.addEventListener('gen_error', (e) => {
        genFinished = true;
        stopTimer();
        const data = JSON.parse(e.data);
        genLog(`错误: ${data.msg}`, 'error');
        if (statusText) statusText.textContent = data.msg;
        if (genHint) genHint.innerHTML = `<span style="color:#cf222e;">⚠ ${data.msg}</span>
            <br><br>可能的原因：未配置 API Key 或 API 调用失败。
            <br>请检查 <code>.env</code> 文件中的 <code>LLM_API_KEY</code> 是否正确配置。`;
        if (genFill) { genFill.style.width = '100%'; genFill.style.background = '#cf222e'; }
        evtSource.close();
        genLog('SSE 连接已关闭（出错）', 'error');
    });

    evtSource.onerror = () => {
        if (genFinished) return;
        if (evtSource.readyState === EventSource.CLOSED) {
            genLog('SSE 连接断开 (readyState=CLOSED)', 'error');
            stopTimer();
            if (genEventCount === 0) {
                genLog('未收到任何事件 — 可能服务端异常或 API 调用超时', 'error');
            }
            if (statusText) statusText.textContent = '与服务器连接中断，请检查服务是否在运行。';
            if (genHint) genHint.innerHTML = '<span style="color:#cf222e;">无法连接到生成服务，请确认服务已启动。</span>';
        }
    };
}

function updateSidebarStatus(chapterNum, status) {
    var link = document.querySelector('.sidebar a[data-chapter=\"' + chapterNum + '\"]');
    if (!link) return;
    // Update icon
    var icon = link.querySelector('.status-icon');
    var iconMap = {completed: '✅', generating: '🔄', pending: '⬜', failed: '❌'};
    if (icon) icon.textContent = iconMap[status] || '⬜';
    // Update badge
    var badge = link.querySelector('.status-badge');
    var badgeMap = {completed: '可阅读', generating: '生成中', pending: '待生成', failed: '失败'};
    var clsMap = {completed: 'status-completed', generating: 'status-generating', pending: 'status-pending', failed: 'status-failed'};
    if (badge) {
        badge.textContent = badgeMap[status] || '待生成';
        badge.className = 'status-badge ' + (clsMap[status] || 'status-pending');
    }
    // Update dataset so clicks show correct message
    link.dataset.status = status;
}

// Configure marked.js
marked.setOptions({ breaks: false, gfm: true });

// Mobile menu toggle
function toggleSidebar() {
    document.querySelector('.sidebar').classList.toggle('open');
}

// ---- Auto-init: called immediately when app.js loads (defer ensures DOM is ready) ----
(function() {
    try {
        if (document.getElementById('tutorial-page')) {
            initTutorialPage();
        }
    } catch (e) {
        // Show error visibly on page
        var diag = document.getElementById('js-diag');
        if (diag) {
            diag.textContent = '⬤ JS 错误: ' + e.message;
            diag.style.color = '#cf222e';
        }
        var log = document.getElementById('gen-log-body');
        if (log) {
            log.innerHTML = '<div class="log-line"><span class="log-error">FATAL: ' + e.message + '</span></div>';
        }
    }
})();
