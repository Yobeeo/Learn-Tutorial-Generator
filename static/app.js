// ---- Chapter loading ----
function loadChapter(tutorialId, chapterFile, element) {
    document.querySelectorAll('.sidebar a').forEach(function(a) { a.classList.remove('active'); });
    element.classList.add('active');

    var status = element.dataset.status || 'pending';
    var title = (element.querySelector('.chapter-title') || {}).textContent || '';
    var contentEl = document.getElementById('chapter-content');

    if (status !== 'completed') {
        contentEl.innerHTML = '<div class="empty-state"><h3>' + title + '</h3><p>本章尚未生成，请使用 <code>/learn</code> Skill 继续生成。</p></div>';
        return false;
    }

    contentEl.innerHTML = '<p style="text-align:center;color:#656d76;">加载中…</p>';

    fetch('/api/chapter/' + tutorialId + '/' + chapterFile)
        .then(function(r) { return r.json(); })
        .then(function(data) {
            if (data.content) {
                contentEl.innerHTML = marked.parse(data.content);
                hljs.highlightAll();
            } else {
                contentEl.innerHTML = '<div class="empty-state"><p>内容加载失败</p></div>';
            }
        })
        .catch(function() {
            contentEl.innerHTML = '<div class="empty-state"><p>加载失败，请检查服务是否在运行</p></div>';
        });

    return false;
}

// Configure marked.js
marked.setOptions({ breaks: false, gfm: true });

// Mobile menu toggle
function toggleSidebar() {
    document.querySelector('.sidebar').classList.toggle('open');
}
