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
    if (!document.getElementById('tutorial-page')) return;
    startSSE();
    loadFirstChapter();
}

function loadFirstChapter() {
    const firstLink = document.querySelector('.sidebar a.completed, .sidebar a');
    if (firstLink) firstLink.click();
}

function loadChapter(tutorialId, chapterFile, element) {
    document.querySelectorAll('.sidebar a').forEach(a => a.classList.remove('active'));
    element.classList.add('active');

    fetch(`/api/chapter/${tutorialId}/${chapterFile}`)
        .then(r => r.json())
        .then(data => {
            if (data.content) {
                const html = marked.parse(data.content);
                document.getElementById('chapter-content').innerHTML = html;
                hljs.highlightAll();
            }
        });

    return false;
}

function startSSE() {
    const tutorialId = document.getElementById('tutorial-page').dataset.tutorialId;
    const evtSource = new EventSource(`/api/tutorial/${tutorialId}/generate`);

    evtSource.addEventListener('outline_start', () => {
        document.getElementById('status-text').textContent = '正在规划学习路径...';
    });

    evtSource.addEventListener('outline_complete', (e) => {
        const data = JSON.parse(e.data);
        document.getElementById('status-text').textContent = `已规划 ${data.chapters.length} 章，开始生成...`;
        setTimeout(() => location.reload(), 1000);
    });

    evtSource.addEventListener('chapter_start', (e) => {
        const data = JSON.parse(e.data);
        document.getElementById('status-text').textContent =
            `正在生成第 ${data.chapter}/${data.total} 章：${data.title}`;
        updateSidebarStatus(data.chapter, 'generating');
    });

    evtSource.addEventListener('content_delta', (e) => {
        // Content streaming — handled separately
    });

    evtSource.addEventListener('chapter_complete', (e) => {
        const data = JSON.parse(e.data);
        updateSidebarStatus(data.chapter, 'completed');
        updateProgress(data.chapter);
    });

    evtSource.addEventListener('all_complete', () => {
        document.getElementById('status-text').textContent = '全部章节生成完毕！';
        document.querySelector('.progress-bar .fill').style.width = '100%';
        evtSource.close();
    });

    evtSource.onerror = () => {
        document.getElementById('status-text').textContent = '生成中断，刷新页面继续...';
    };
}

function updateSidebarStatus(chapterNum, status) {
    const icon = document.querySelector(`.sidebar a[data-chapter="${chapterNum}"] .status-icon`);
    if (icon) {
        icon.textContent = status === 'completed' ? '✅' : '🔄';
    }
}

function updateProgress(completed) {
    const total = parseInt(document.getElementById('tutorial-page').dataset.totalChapters);
    const pct = Math.round((completed / total) * 100);
    document.querySelector('.progress-bar .fill').style.width = pct + '%';
}

// Configure marked.js
marked.setOptions({ breaks: false, gfm: true });

// Mobile menu toggle
function toggleSidebar() {
    document.querySelector('.sidebar').classList.toggle('open');
}
