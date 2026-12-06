(function () {
  'use strict';

  var SIZE = 15;
  var POLL_MS = 400;
  var STAR_POINTS = [[3, 3], [11, 3], [7, 7], [3, 11], [11, 11]];

  function $(id) { return document.getElementById(id); }

  var views = { wait: $('waitView'), join: $('joinView'), game: $('gameView') };
  var canvas = $('board');
  var ctx = canvas.getContext('2d');

  var app = {
    token: null,
    host: false,
    state: null,
    busy: false,
    pollTimer: null,
    pollInFlight: false,
    errorCount: 0,
    ended: false,
    confirmKind: null,
    dpr: Math.max(1, window.devicePixelRatio || 1),
    layout: { size: 0, pad: 0, cell: 0 }
  };

  function show(name) {
    Object.keys(views).forEach(function (key) {
      views[key].hidden = key !== name;
    });
  }

  var toastTimer = null;
  function toast(text, ms) {
    var el = $('toast');
    el.textContent = text;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, ms || 1600);
  }

  function api(path, body) {
    var controller = new AbortController();
    var timeout = setTimeout(function () { controller.abort(); }, 6000);
    return fetch(path, {
      method: body ? 'POST' : 'GET',
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      cache: 'no-store',
      signal: controller.signal
    }).then(function (response) {
      return response.json().catch(function () { return {}; }).then(function (data) {
        if (!response.ok) {
          var error = new Error(data && data.error ? data.error : ('请求失败 ' + response.status));
          error.status = response.status;
          throw error;
        }
        return data;
      });
    }).finally(function () {
      clearTimeout(timeout);
    });
  }

  /* ---------------- 绘制 ---------------- */

  function computeLayout() {
    var wrap = canvas.parentElement;
    var width = Math.max(240, Math.min(520, Math.floor(wrap.clientWidth)));
    var pad = Math.round(width * 0.055);
    var cell = (width - pad * 2) / (SIZE - 1);
    app.layout = { size: width, pad: pad, cell: cell };
    canvas.style.width = width + 'px';
    canvas.style.height = width + 'px';
    canvas.width = Math.round(width * app.dpr);
    canvas.height = Math.round(width * app.dpr);
    ctx.setTransform(app.dpr, 0, 0, app.dpr, 0, 0);
  }

  function ensureLayout() {
    var wrap = canvas.parentElement;
    var width = Math.max(240, Math.min(520, Math.floor(wrap.clientWidth)));
    if (width > 0 && width !== app.layout.size) {
      computeLayout();
    }
  }

  function pointOf(x, y) {
    return [app.layout.pad + x * app.layout.cell, app.layout.pad + y * app.layout.cell];
  }

  function drawStone(px, py, radius, black) {
    ctx.save();
    ctx.beginPath();
    ctx.arc(px, py, radius, 0, Math.PI * 2);
    var gradient = ctx.createRadialGradient(
      px - radius * 0.35, py - radius * 0.4, radius * 0.15,
      px, py, radius
    );
    if (black) {
      gradient.addColorStop(0, '#4a4a4a');
      gradient.addColorStop(1, '#141414');
    } else {
      gradient.addColorStop(0, '#ffffff');
      gradient.addColorStop(1, '#dcd7cd');
    }
    ctx.fillStyle = gradient;
    ctx.fill();
    ctx.strokeStyle = black ? 'rgba(0,0,0,0.35)' : 'rgba(120,110,95,0.55)';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
  }

  function drawBoard(state) {
    var size = app.layout.size;
    var pad = app.layout.pad;
    var cell = app.layout.cell;
    if (!size) return;

    ctx.clearRect(0, 0, size, size);

    ctx.fillStyle = '#e7cba0';
    ctx.fillRect(0, 0, size, size);
    ctx.strokeStyle = 'rgba(140, 96, 45, 0.10)';
    ctx.lineWidth = 1;
    for (var i = 1; i < 26; i++) {
      var y = (size / 26) * i + (i % 3);
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(size, y + 2);
      ctx.stroke();
    }

    ctx.strokeStyle = '#6f4e29';
    ctx.lineWidth = Math.max(1, size / 500);
    var start = pointOf(0, 0);
    var end = pointOf(SIZE - 1, SIZE - 1);
    for (var k = 0; k < SIZE; k++) {
      var vx = pointOf(k, 0)[0];
      var hy = pointOf(0, k)[1];
      ctx.beginPath();
      ctx.moveTo(vx, start[1]);
      ctx.lineTo(vx, end[1]);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(start[0], hy);
      ctx.lineTo(end[0], hy);
      ctx.stroke();
    }

    ctx.lineWidth = Math.max(1.5, size / 340);
    ctx.strokeRect(start[0], start[1], end[0] - start[0], end[1] - start[1]);

    ctx.fillStyle = '#6f4e29';
    STAR_POINTS.forEach(function (point) {
      var star = pointOf(point[0], point[1]);
      ctx.beginPath();
      ctx.arc(star[0], star[1], Math.max(1.8, cell * 0.08), 0, Math.PI * 2);
      ctx.fill();
    });

    var radius = cell * 0.44;
    for (var gy = 0; gy < SIZE; gy++) {
      for (var gx = 0; gx < SIZE; gx++) {
        var value = state.board.charCodeAt(gy * SIZE + gx) - 48;
        if (!value) continue;
        var point = pointOf(gx, gy);
        drawStone(point[0], point[1], radius, value === 1);
      }
    }

    if (state.last) {
      var lastPoint = pointOf(state.last[0], state.last[1]);
      ctx.fillStyle = '#b4442f';
      ctx.beginPath();
      ctx.arc(lastPoint[0], lastPoint[1], Math.max(2, cell * 0.09), 0, Math.PI * 2);
      ctx.fill();
    }

    if (state.status === 'finished' && state.winLine && state.winLine.length >= 2) {
      var first = pointOf(state.winLine[0][0], state.winLine[0][1]);
      var last = pointOf(
        state.winLine[state.winLine.length - 1][0],
        state.winLine[state.winLine.length - 1][1]
      );
      ctx.strokeStyle = 'rgba(180, 68, 47, 0.85)';
      ctx.lineWidth = Math.max(2, cell * 0.09);
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(first[0], first[1]);
      ctx.lineTo(last[0], last[1]);
      ctx.stroke();
    }
  }

  /* ---------------- 状态渲染 ---------------- */

  function renderState(state) {
    app.state = state;
    if (state.status === 'waiting') {
      show('wait');
      if (app.host) renderInvite();
      return;
    }
    show('game');
    ensureLayout();

    $('colorChip').textContent = state.you === 1 ? '执黑' : '执白';
    var turnText = $('turnText');
    if (state.status === 'finished') {
      turnText.textContent = state.winner === 0 ? '和棋' : (state.winner === state.you ? '你赢了' : '对方获胜');
    } else if (state.undoBy && state.undoBy !== state.you) {
      turnText.textContent = '对方申请悔棋';
    } else if (state.restartBy && state.restartBy !== state.you) {
      turnText.textContent = '对方申请再来一局';
    } else if (state.undoBy === state.you) {
      turnText.textContent = '等待对方确认悔棋';
    } else if (state.restartBy === state.you) {
      turnText.textContent = '等待对方确认再来一局';
    } else {
      turnText.textContent = state.turn === state.you ? '轮到你落子' : '等待对方落子';
    }

    $('undoBtn').hidden = !(state.status === 'playing' && state.moves > 0 && !state.undoBy);
    $('resignBtn').hidden = state.status !== 'playing';
    $('restartBtn').hidden = state.status !== 'finished' || state.restartBy !== 0;
    $('exitBtn').hidden = false;

    var banner = $('banner');
    if (state.status === 'finished') {
      banner.hidden = false;
      banner.className = 'banner finished';
      banner.textContent = state.winner === 0 ? '和棋' : (state.winner === state.you ? '你赢了' : '对方获胜');
    } else if (app.errorCount >= 3) {
      banner.hidden = false;
      banner.className = 'banner warn';
      banner.textContent = '连接中断，正在重连…';
    } else if (state.status === 'playing' && state.oppOnline === false) {
      banner.hidden = false;
      banner.className = 'banner warn';
      banner.textContent = '对方连接中断，等待重连…';
    } else {
      banner.hidden = true;
    }

    renderPrompt(state);

    drawBoard(state);
  }

  /**
   * 确认框统一用页面内元素实现，不依赖 window.confirm：
   * Android WebView 未设置 WebChromeClient 时 confirm 会被直接忽略，
   * 导致主机（WebView 内）点“认输/退出”没有反应。
   */
  function setPrompt(kind, text, yesLabel, noLabel) {
    var prompt = $('prompt');
    prompt.hidden = false;
    prompt.dataset.kind = kind;
    $('promptText').textContent = text;
    $('promptYes').textContent = yesLabel;
    $('promptNo').textContent = noLabel;
  }

  function renderPrompt(state) {
    if (app.confirmKind === 'resign') {
      setPrompt('confirm-resign', '确定认输？本局判对方获胜。', '确定', '取消');
      return;
    }
    if (app.confirmKind === 'exit') {
      setPrompt(
        'confirm-exit',
        app.host ? '退出后对局立即结束，好友将无法继续下棋。确定退出？' : '确定退出本局？',
        '确定',
        '取消'
      );
      return;
    }
    if (state && state.status === 'playing' && state.undoBy && state.undoBy !== state.you) {
      setPrompt('undo', '对方申请悔棋', '同意', '拒绝');
    } else if (state && state.status === 'finished' && state.restartBy && state.restartBy !== state.you) {
      setPrompt('restart', '对方请求再来一局', '同意', '拒绝');
    } else {
      $('prompt').hidden = true;
    }
  }

  function renderInvite() {
    api('/api/info?t=' + encodeURIComponent(app.token)).then(function (info) {
      $('waitStatus').textContent = '等待好友加入…';
      $('inviteLink').value = info.url;
      var img = $('qrImg');
      if (!img.dataset.loaded) {
        img.src = '/api/qr.png?t=' + encodeURIComponent(app.token);
        img.dataset.loaded = '1';
      }
    }).catch(function (error) {
      $('waitStatus').textContent = '无法获取邀请链接：' + error.message;
    });
  }

  /* ---------------- 轮询 ---------------- */

  function startPolling() {
    if (app.pollTimer || app.pollInFlight) return;
    app.pollTimer = setTimeout(tick, POLL_MS);
  }

  function stopPolling() {
    if (app.pollTimer) {
      clearTimeout(app.pollTimer);
      app.pollTimer = null;
    }
  }

  function tick() {
    app.pollTimer = null;
    if (!app.token || app.ended) return;
    if (app.pollInFlight) {
      app.pollTimer = setTimeout(tick, POLL_MS);
      return;
    }
    app.pollInFlight = true;
    api('/api/state?t=' + encodeURIComponent(app.token)).then(function (state) {
      app.errorCount = 0;
      $('netDot').className = 'dot ok';
      renderState(state);
    }).catch(function (error) {
      if (error.status === 401 || error.status === 403) {
        sessionLost(error.message);
        return;
      }
      app.errorCount += 1;
      $('netDot').className = 'dot bad';
      if (app.state) renderState(app.state);
      if (app.errorCount >= 30) {
        sessionLost('连接已断开');
        return;
      }
    }).finally(function () {
      app.pollInFlight = false;
      if (!app.ended && app.token) {
        app.pollTimer = setTimeout(tick, POLL_MS);
      }
    });
  }

  function sessionLost(message) {
    app.ended = true;
    stopPolling();
    show('join');
    $('joinStatus').textContent = app.host
      ? '对局已结束。请返回首页重新创建对局。'
      : (message || '对局已结束');
  }

  /* ---------------- 操作 ---------------- */

  function post(path, body) {
    if (app.busy) return;
    app.busy = true;
    api(path, body).then(function (state) {
      if (state && state.board) renderState(state);
    }).catch(function (error) {
      toast(error.message || '操作失败');
    }).finally(function () {
      app.busy = false;
    });
  }

  function onBoardClick(event) {
    var state = app.state;
    if (!state || state.status !== 'playing' || app.busy) return;
    if (state.undoBy || state.restartBy) {
      toast('等待对方确认中');
      return;
    }
    if (state.turn !== state.you) {
      toast('还没轮到你落子');
      return;
    }
    var rect = canvas.getBoundingClientRect();
    var px = event.clientX - rect.left;
    var py = event.clientY - rect.top;
    var cell = app.layout.cell;
    var pad = app.layout.pad;
    var gx = Math.round((px - pad) / cell);
    var gy = Math.round((py - pad) / cell);
    if (gx < 0 || gx >= SIZE || gy < 0 || gy >= SIZE) return;
    var center = pointOf(gx, gy);
    if (Math.hypot(px - center[0], py - center[1]) > cell * 0.62) return;
    if (state.board.charCodeAt(gy * SIZE + gx) !== 48) {
      toast('这里已经有棋子');
      return;
    }
    post('/api/move', { t: app.token, x: gx, y: gy, v: state.v });
  }

  function respondPrompt(accept) {
    var prompt = $('prompt');
    var kind = prompt.dataset.kind;
    if (kind === 'confirm-resign') {
      app.confirmKind = null;
      prompt.hidden = true;
      if (accept) post('/api/resign', { t: app.token });
      return;
    }
    if (kind === 'confirm-exit') {
      app.confirmKind = null;
      prompt.hidden = true;
      if (accept) performExit();
      return;
    }
    if (!kind || !app.state) return;
    var action = accept ? 'accept' : 'reject';
    post(kind === 'undo' ? '/api/undo' : '/api/restart', { t: app.token, action: action });
  }

  function copyLink() {
    var link = $('inviteLink').value;
    if (!link) return;
    function fallback() {
      var input = $('inviteLink');
      input.removeAttribute('readonly');
      input.select();
      document.execCommand('copy');
      input.setAttribute('readonly', 'readonly');
      toast('链接已复制');
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(link).then(function () {
        toast('链接已复制');
      }).catch(fallback);
    } else {
      fallback();
    }
  }

  function joinFromPath() {
    var invite = location.pathname.slice('/j/'.length);
    show('join');
    $('joinStatus').textContent = '正在加入对局…';
    api('/api/join', { invite: invite }).then(function (result) {
      app.token = result.token;
      app.host = false;
      sessionStorage.setItem('qg_token', app.token);
      sessionStorage.setItem('qg_host', '0');
      startPolling();
    }).catch(function (error) {
      if (error.status === 409) {
        $('joinStatus').textContent = '对局已满，无法加入。';
      } else if (error.status === 403) {
        $('joinStatus').textContent = '邀请链接无效或已失效。';
      } else {
        $('joinStatus').textContent = '无法加入对局：' + error.message;
      }
    });
  }

  function performExit() {
    if (app.host) {
      api('/api/close', { t: app.token }).catch(function () { }).then(function () {
        sessionLost('对局已结束');
      });
    } else {
      app.ended = true;
      stopPolling();
      show('join');
      $('joinStatus').textContent = '已退出对局，可关闭本页面。';
    }
  }

  function exitRoom() {
    app.confirmKind = 'exit';
    renderPrompt(app.state);
  }

  function requestResign() {
    app.confirmKind = 'resign';
    renderPrompt(app.state);
  }

  /* ---------------- 启动 ---------------- */

  function boot() {
    computeLayout();

    var params = new URLSearchParams(location.search);
    var queryToken = params.get('t');
    if (queryToken) {
      app.token = queryToken;
      app.host = true;
      sessionStorage.setItem('qg_token', queryToken);
      sessionStorage.setItem('qg_host', '1');
    } else {
      var saved = sessionStorage.getItem('qg_token');
      if (saved) {
        app.token = saved;
        app.host = sessionStorage.getItem('qg_host') === '1';
      }
    }

    canvas.addEventListener('click', onBoardClick);
    $('copyBtn').addEventListener('click', copyLink);
    $('promptYes').addEventListener('click', function () { respondPrompt(true); });
    $('promptNo').addEventListener('click', function () { respondPrompt(false); });
    $('undoBtn').addEventListener('click', function () { post('/api/undo', { t: app.token, action: 'request' }); });
    $('resignBtn').addEventListener('click', requestResign);
    $('restartBtn').addEventListener('click', function () {
      post('/api/restart', { t: app.token, action: 'request' });
    });
    $('exitBtn').addEventListener('click', exitRoom);

    window.addEventListener('resize', function () {
      computeLayout();
      if (app.state) drawBoard(app.state);
    });

    if (location.pathname.indexOf('/j/') === 0) {
      if (app.token && app.host) {
        // 主机误开邀请链接：直接按主机身份继续
        startPolling();
      } else if (app.token) {
        startPolling();
      } else {
        joinFromPath();
      }
      return;
    }

    if (app.token) {
      startPolling();
      return;
    }

    show('join');
    $('joinStatus').textContent = '请通过主机分享的二维码或链接加入对局。';
  }

  boot();
})();
