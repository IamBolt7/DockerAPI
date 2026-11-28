(() => {
  const GITHUB_REPO = 'https://github.com/IamBolt7/DockerAPI';

  const ROUTES = [
    {
      method: 'GET',
      path: '/',
      auth: 'Public',
      description: 'Returns service metadata, framework version, container hostname, and endpoint map.',
      sampleBody: null,
    },
    {
      method: 'GET',
      path: '/health',
      auth: 'Public',
      description: 'Checks SQLite database connectivity and reports container liveness.',
      sampleBody: null,
    },
    {
      method: 'POST',
      path: '/register',
      auth: 'Public',
      description: 'Registers a new student account with a bcrypt-hashed password.',
      sampleBody: JSON.stringify(
        {
          name: 'Riya Mehta',
          email: 'riya.demo@upes.ac.in',
          branch: 'CSE',
          year: 3,
          password: 'DemoPassword123',
        },
        null,
        2
      ),
    },
    {
      method: 'POST',
      path: '/students',
      auth: 'Public',
      description: 'Registration alias for creating a new student record.',
      sampleBody: JSON.stringify(
        {
          name: 'Kabir Sen',
          email: 'kabir.demo@upes.ac.in',
          branch: 'Cloud Computing',
          year: 2,
          password: 'DemoPassword123',
        },
        null,
        2
      ),
    },
    {
      method: 'POST',
      path: '/login',
      auth: 'Public',
      description: 'Verifies email and password and issues a signed HS256 JWT token.',
      sampleBody: JSON.stringify(
        {
          email: 'riya.demo@upes.ac.in',
          password: 'DemoPassword123',
        },
        null,
        2
      ),
    },
    {
      method: 'GET',
      path: '/me',
      auth: 'Bearer JWT',
      description: 'Returns the profile of the currently authenticated student.',
      sampleBody: null,
    },
    {
      method: 'GET',
      path: '/protected',
      auth: 'Bearer JWT',
      description: 'Protected verification route returning the active user ID and role.',
      sampleBody: null,
    },
    {
      method: 'GET',
      path: '/students',
      auth: 'Public',
      description: 'Lists all students. Supports optional ?branch= and ?limit= query parameters.',
      sampleBody: null,
    },
    {
      method: 'GET',
      path: '/students/1',
      auth: 'Public',
      description: 'Fetches a single student record by numeric ID.',
      sampleBody: null,
    },
    {
      method: 'PUT',
      path: '/students/1',
      auth: 'Bearer JWT (Owner / Admin)',
      description: 'Updates name, branch, or year for the authenticated student ID.',
      sampleBody: JSON.stringify({ name: 'Updated Name', year: 4 }, null, 2),
    },
    {
      method: 'DELETE',
      path: '/students/1',
      auth: 'Bearer JWT (Owner / Admin)',
      description: 'Deletes a student record when requested by the account owner or an admin.',
      sampleBody: null,
    },
  ];

  const overviewView = document.getElementById('overviewView');
  const routesView = document.getElementById('routesView');
  const docView = document.getElementById('docView');
  const markdownContent = document.getElementById('markdownContent');
  const docBreadcrumb = document.getElementById('docBreadcrumb');
  const githubSourceLink = document.getElementById('githubSourceLink');
  const routeList = document.getElementById('routeList');
  const baseUrlInput = document.getElementById('baseUrlInput');
  const jwtTokenInput = document.getElementById('jwtTokenInput');
  const pingHealthBtn = document.getElementById('pingHealthBtn');
  const healthStatus = document.getElementById('healthStatus');
  const themeToggle = document.getElementById('themeToggle');

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    themeToggle.textContent = theme === 'dark' ? 'Light' : 'Dark';
    try {
      localStorage.setItem('dockerapi-theme', theme);
    } catch (_) {}
  }

  themeToggle.addEventListener('click', () => {
    const current = document.documentElement.getAttribute('data-theme') || 'light';
    applyTheme(current === 'dark' ? 'light' : 'dark');
  });

  try {
    const savedTheme = localStorage.getItem('dockerapi-theme');
    if (savedTheme === 'dark' || savedTheme === 'light') {
      applyTheme(savedTheme);
    }
  } catch (_) {}

  function escapeHtml(text) {
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  function renderInline(text) {
    return escapeHtml(text)
      .replace(/!\[([^\]]*)\]\([^)]+\)/g, '')
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, href) => {
        if (href.endsWith('.md') && !href.startsWith('http')) {
          const clean = href.replace(/^\.\//, '');
          return `<a href="#doc=${encodeURIComponent(clean)}" data-inline-doc="${clean}">${label}</a>`;
        }
        return `<a href="${href}" target="_blank" rel="noopener noreferrer">${label}</a>`;
      })
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/\*([^*]+)\*/g, '<em>$1</em>');
  }

  function renderMarkdown(md) {
    const lines = md.replace(/\r\n/g, '\n').split('\n');
    const html = [];
    let inCode = false;
    let codeBuffer = [];
    let inList = false;
    let tableRows = [];

    function flushList() {
      if (inList) {
        html.push('</ul>');
        inList = false;
      }
    }

    function flushTable() {
      if (!tableRows.length) return;
      const rows = tableRows.filter((row) => !/^\|[\s:-]+\|/.test(row));
      if (!rows.length) {
        tableRows = [];
        return;
      }
      html.push('<table>');
      rows.forEach((row, idx) => {
        const cells = row
          .replace(/^\|/, '')
          .replace(/\|$/, '')
          .split('|')
          .map((c) => c.trim());
        const tag = idx === 0 ? 'th' : 'td';
        html.push('<tr>' + cells.map((c) => `<${tag}>${renderInline(c)}</${tag}>`).join('') + '</tr>');
      });
      html.push('</table>');
      tableRows = [];
    }

    for (const line of lines) {
      if (line.startsWith('```')) {
        flushList();
        flushTable();
        if (inCode) {
          html.push(`<pre><code>${escapeHtml(codeBuffer.join('\n'))}</code></pre>`);
          codeBuffer = [];
          inCode = false;
        } else {
          inCode = true;
        }
        continue;
      }

      if (inCode) {
        codeBuffer.push(line);
        continue;
      }

      if (line.trim().startsWith('|') && line.trim().endsWith('|')) {
        flushList();
        tableRows.push(line.trim());
        continue;
      } else {
        flushTable();
      }

      if (!line.trim()) {
        flushList();
        continue;
      }

      if (/^---+$/.test(line.trim())) {
        flushList();
        html.push('<hr />');
        continue;
      }

      const heading = line.match(/^(#{1,4})\s+(.*)$/);
      if (heading) {
        flushList();
        const level = heading[1].length;
        html.push(`<h${level}>${renderInline(heading[2])}</h${level}>`);
        continue;
      }

      const listItem = line.match(/^[-*]\s+(.*)$/) || line.match(/^\d+\.\s+(.*)$/);
      if (listItem) {
        if (!inList) {
          html.push('<ul>');
          inList = true;
        }
        html.push(`<li>${renderInline(listItem[1])}</li>`);
        continue;
      }

      flushList();
      html.push(`<p>${renderInline(line)}</p>`);
    }

    flushList();
    flushTable();
    return html.join('\n');
  }

  function resolveRelativeDoc(currentDoc, target) {
    if (target.startsWith('docs/') || target === 'README.md') return target;
    if (currentDoc.startsWith('docs/')) {
      if (target.startsWith('../')) return target.replace('../', '');
      return `docs/${target.replace(/^\.\//, '')}`;
    }
    return target.replace(/^\.\//, '');
  }

  async function openDoc(docPath) {
    overviewView.hidden = true;
    routesView.hidden = true;
    docView.hidden = false;

    docBreadcrumb.textContent = docPath;
    githubSourceLink.href = `${GITHUB_REPO}/blob/main/${docPath}`;

    document.querySelectorAll('.doc-nav-item').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.doc === docPath);
    });
    document.querySelectorAll('.nav-link').forEach((el) => {
      el.classList.toggle('active', el.dataset.doc === docPath);
    });

    markdownContent.innerHTML = '<p>Loading document...</p>';
    try {
      const res = await fetch(docPath);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const text = await res.text();
      markdownContent.innerHTML = renderMarkdown(text);
      markdownContent.querySelectorAll('[data-inline-doc]').forEach((a) => {
        a.addEventListener('click', (e) => {
          e.preventDefault();
          const nextDoc = resolveRelativeDoc(docPath, a.getAttribute('data-inline-doc'));
          window.location.hash = `doc=${encodeURIComponent(nextDoc)}`;
        });
      });
    } catch (err) {
      markdownContent.innerHTML = `<p>Unable to load <code>${escapeHtml(docPath)}</code> over local file protocol. Serve this folder with <code>python3 -m http.server</code> or open the hosted GitHub Pages portal.</p>`;
    }
  }

  function showView(name) {
    overviewView.hidden = name !== 'overview';
    routesView.hidden = name !== 'routes';
    docView.hidden = true;

    document.querySelectorAll('.nav-link').forEach((el) => {
      el.classList.toggle('active', el.dataset.view === name);
    });
  }

  function buildRouteCards() {
    routeList.innerHTML = '';
    ROUTES.forEach((route, index) => {
      const card = document.createElement('div');
      card.className = 'route-card';
      card.innerHTML = `
        <div class="route-top">
          <div class="route-sig">
            <span class="method-badge">${route.method}</span>
            <span class="route-path" id="path-${index}" contenteditable="true" title="Click to edit path parameters">${route.path}</span>
            <span class="auth-tag">${route.auth}</span>
          </div>
          <button class="btn btn-solid" type="button" data-run-route="${index}">Send Request</button>
        </div>
        <p class="route-desc">${route.description}</p>
        <div class="route-controls">
          ${route.sampleBody ? `<textarea id="body-${index}" rows="5">${route.sampleBody}</textarea>` : ''}
        </div>
        <pre class="route-output" id="output-${index}"><code></code></pre>
      `;
      routeList.appendChild(card);
    });

    routeList.querySelectorAll('[data-run-route]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const idx = Number(btn.getAttribute('data-run-route'));
        const route = ROUTES[idx];
        const base = baseUrlInput.value.trim().replace(/\/$/, '');
        const path = document.getElementById(`path-${idx}`).textContent.trim();
        const out = document.getElementById(`output-${idx}`);
        const code = out.querySelector('code');
        out.classList.add('visible');
        code.textContent = 'Sending request...';

        const headers = {};
        const token = jwtTokenInput.value.trim();
        if (token) headers['Authorization'] = `Bearer ${token}`;

        const options = { method: route.method, headers };
        const bodyEl = document.getElementById(`body-${idx}`);
        if (bodyEl && route.method !== 'GET' && route.method !== 'DELETE') {
          headers['Content-Type'] = 'application/json';
          options.body = bodyEl.value;
        }

        try {
          const res = await fetch(`${base}${path}`, options);
          const raw = await res.text();
          let formatted = raw;
          try {
            const parsed = JSON.parse(raw);
            formatted = JSON.stringify(parsed, null, 2);
            if (route.path === '/login' && parsed.access_token) {
              jwtTokenInput.value = parsed.access_token;
            }
          } catch (_) {}
          code.textContent = `HTTP ${res.status}\n${formatted}`;
        } catch (err) {
          code.textContent = `Request failed (${err.message}). Make sure DockerAPI is running at ${base}.`;
        }
      });
    });
  }

  pingHealthBtn.addEventListener('click', async () => {
    const base = baseUrlInput.value.trim().replace(/\/$/, '');
    healthStatus.textContent = 'Checking /health...';
    try {
      const res = await fetch(`${base}/health`);
      const data = await res.json();
      healthStatus.textContent = `Connected (HTTP ${res.status}): ${JSON.stringify(data)}`;
    } catch (err) {
      healthStatus.textContent = `No local container reachable at ${base} (${err.message}).`;
    }
  });

  document.addEventListener('click', (e) => {
    const viewBtn = e.target.closest('[data-view]');
    if (viewBtn) {
      e.preventDefault();
      window.location.hash = viewBtn.dataset.view;
      return;
    }
    const docBtn = e.target.closest('[data-doc]');
    if (docBtn) {
      e.preventDefault();
      window.location.hash = `doc=${encodeURIComponent(docBtn.dataset.doc)}`;
    }
  });

  document.getElementById('backOverviewBtn').addEventListener('click', () => {
    window.location.hash = 'overview';
  });

  function handleHash() {
    const hash = window.location.hash.replace(/^#/, '');
    if (hash.startsWith('doc=')) {
      const docPath = decodeURIComponent(hash.slice(4));
      openDoc(docPath);
    } else if (hash === 'routes') {
      showView('routes');
    } else {
      showView('overview');
    }
  }

  buildRouteCards();
  window.addEventListener('hashchange', handleHash);
  handleHash();
})();
