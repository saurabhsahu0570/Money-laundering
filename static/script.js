document.addEventListener('DOMContentLoaded', function () {
    const networkContainer = document.getElementById('network');
    const loader = document.getElementById('loader');
    const infoPanel = document.getElementById('node-details');
    const slider = document.getElementById('score-slider');
    const sliderValue = document.getElementById('slider-value');
    const accountsTableBody = document.querySelector('#accounts-table tbody');

    // --- YEH OPTIONS OBJECT THEEK KIYA GAYA HAI ---
    const options = {
        nodes: {
            shape: 'dot',
            borderWidth: 3,
            // Yeh global font setting hai
            font: {
                size: 16,
                color: '#343434',
                strokeWidth: 4,
                strokeColor: 'rgba(255, 255, 255, 0.8)'
            },
        },
        edges: {
            width: 1.5, arrows: { to: { enabled: true, scaleFactor: 0.7 } },
            color: { color: '#cccccc', highlight: '#555555' },
            smooth: { type: 'continuous' },
            font: { size: 0 },
        },
        physics: {
            solver: 'forceAtlas2Based',
            forceAtlas2Based: { gravitationalConstant: -100, centralGravity: 0.005, springLength: 400, springConstant: 0.1, avoidOverlap: 1.5 },
        },
        interaction: { hover: true, tooltipDelay: 200, navigationButtons: true },
        // Har group ke liye alag se font setting add ki gayi hai taaki koi galti na ho
        groups: {
            Account: {
                shape: 'dot',
                font: { size: 16, color: '#343434', strokeWidth: 4, strokeColor: 'rgba(255, 255, 255, 0.8)' }
            },
            IPAddress: {
                color: '#2979ff',
                shape: 'square',
                font: { size: 16, color: '#343434', strokeWidth: 4, strokeColor: 'rgba(255, 255, 255, 0.8)' }
            },
            DeviceID: {
                color: '#00e676',
                shape: 'triangle',
                font: { size: 16, color: '#343434', strokeWidth: 4, strokeColor: 'rgba(255, 255, 255, 0.8)' }
            }
        }
    };

    let network = null;
    let allNodes = new vis.DataSet();
    let allEdges = new vis.DataSet();
    let visibleNodes = new vis.DataSet();

    async function drawGraph() {
        try {
            const response = await fetch('/api/graph-data');
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            const data = await response.json();
            loader.style.display = 'none';
            if (data.error) throw new Error(data.error);

            if (data.alerts && data.alerts.length > 0) {
                setupAlerts(data.alerts);
            }

            const mappedNodes = data.nodes.map(node => {
                return {
                    ...node,
                    label: node.id,
                    title: `<b>${node.group}: ${node.id}</b><br>Score: ${node.suspicion_score != null ? node.suspicion_score.toFixed(2) : 'N/A'}<br><b>Network ID: ${node.community || 'N/A'}</b>`,
                    color: node.group === 'Account' ? getColorFromScore(node.suspicion_score) : null,
                    size: node.group === 'Account' && node.suspicion_score != null ? 15 + (node.suspicion_score * 50) : 20,
                };
            });

            allNodes.clear();
            allEdges.clear();
            allNodes.add(mappedNodes);
            allEdges.add(data.edges.map((edge, i) => ({...edge, id: i})));

            network = new vis.Network(networkContainer, { nodes: visibleNodes, edges: allEdges }, options);

            setupEventListeners();
            populateAccountsTable();
            applyFilter();
        } catch (error) {
            loader.innerHTML = `<span>🔥 Failed to load graph. Error: ${error.message}</span>`;
            console.error('Error:', error);
        }
    }

    function setupEventListeners() {
        slider.addEventListener('input', () => { sliderValue.textContent = slider.value; applyFilter(); });
        network.on("click", params => {
            const nodeId = params.nodes[0];
            if (nodeId) {
                displayNodeInfo(nodeId);
            } else {
                infoPanel.innerHTML = '<p class="placeholder">Click a node to see details.</p>';
                document.getElementById('investigation-tools').style.display = 'none';
                document.getElementById('case-management-panel').style.display = 'none';
                resetHighlights();
            }
        });
    }

    function displayNodeInfo(nodeId) {
        const nodeData = allNodes.get(nodeId);
        let infoHtml = `<strong class="info-id">ID:</strong> ${nodeData.id}<br><strong class="info-type">Type:</strong> ${nodeData.group}<br>`;
        if (nodeData.group === 'Account') {
            const scoreColor = nodeData.suspicion_score > 0.6 ? 'var(--suspicious-high)' : 'var(--suspicious-low)';
            const scoreText = nodeData.suspicion_score != null ? nodeData.suspicion_score.toFixed(3) : 'N/A';
            const reasonsHtml = Array.isArray(nodeData.reasons) ? nodeData.reasons.map(reason => `<li>${reason}</li>`).join('') : `<li>${nodeData.reasons}</li>`;
            infoHtml += `<strong>Suspicion Score:</strong> <span class="score" style="background-color: ${scoreColor};">${scoreText}</span> <strong>Network ID:</strong> ${nodeData.community || 'N/A'}<br><strong>Reasons:</strong> <ul class="reasons-list">${reasonsHtml}</ul> <strong>Location:</strong> ${nodeData.city}, ${nodeData.country}`;
        } else {
             infoHtml += `<strong>Connected Accounts:</strong> ${nodeData.connection_count || 0}<br>`;
        }
        infoPanel.innerHTML = infoHtml;

        const investigationTools = document.getElementById('investigation-tools');
        const caseManagementPanel = document.getElementById('case-management-panel');

        if (nodeData.group === 'Account') {
            investigationTools.style.display = 'block';
            caseManagementPanel.style.display = 'block';

            document.getElementById('source-node-label').innerText = nodeId;
            document.getElementById('highlight-community-btn').onclick = () => highlightCommunity(nodeData.community);
            document.getElementById('find-path-btn').onclick = () => findAndHighlightPath(nodeId);

            loadCaseDetails(nodeId);
            document.getElementById('add-note-btn').onclick = () => saveCaseDetails(nodeId);

        } else {
            investigationTools.style.display = 'none';
            caseManagementPanel.style.display = 'none';
        }
    }

    // *** YAHAN PAR FIX KIYA GAYA HAI ***
    function applyFilter() {
        const minScore = parseFloat(slider.value);
        const filteredIds = allNodes.getIds({
            filter: node => (
                node.group !== 'Account' ||      // Hamesha Non-Account nodes (IP, Device) dikhao
                node.suspicion_score == null ||   // Hamesha woh Accounts dikhao jinka score NULL hai
                node.suspicion_score >= minScore  // Ya woh Accounts dikhao jinka score slider se match karta hai
            )
        });
        visibleNodes.clear();
        visibleNodes.add(allNodes.get(filteredIds));
    }


    function populateAccountsTable() {
        const accounts = allNodes.get({ filter: node => node.group === 'Account', order: (a, b) => (b.suspicion_score || 0) - (a.suspicion_score || 0), returnType: 'Array' });
        accountsTableBody.innerHTML = '';
        accounts.forEach(account => {
            const row = document.createElement('tr');
            row.innerHTML = `<td>${account.id}</td><td>${account.suspicion_score != null ? account.suspicion_score.toFixed(2) : 'N/A'}</td>`;
            row.onclick = () => { network.focus(account.id, { scale: 1.5, animation: true }); displayNodeInfo(account.id); };
            accountsTableBody.appendChild(row);
        });
    }

    function getColorFromScore(score) {
        if (score == null) return { border: '#9e9e9e', background: '#e0e0e0' }; // Color for NULL score nodes
        const lowColor = { r: 56, g: 142, b: 60 };
        const highColor = { r: 211, g: 47, b: 47 };
        const r = Math.floor(lowColor.r + (highColor.r - lowColor.r) * score);
        const g = Math.floor(lowColor.g + (highColor.g - lowColor.g) * score);
        const b = Math.floor(lowColor.b + (highColor.b - lowColor.b) * score);
        return { border: `rgb(${r},${g},${b})`, background: `rgba(${r},${g},${b}, 0.8)` };
    }

    function highlightCommunity(communityId) {
        if (communityId == null) {
            alert("This account is not part of a detected network.");
            return;
        }

        resetHighlights();

        const communityNodeIds = allNodes.getIds({
            filter: item => item.community === communityId
        });

        const communityNodes = allNodes.get(communityNodeIds);
        communityNodes.forEach(node => {
            if (!visibleNodes.get(node.id)) {
                visibleNodes.add(node);
            }
        });

        network.setSelection({ nodes: communityNodeIds });
        network.focus(communityNodeIds[0], { scale: 1.2, animation: true });
    }

    async function findAndHighlightPath(sourceId) {
        const targetId = document.getElementById('target-node-input').value;
        if (!targetId.trim()) {
            alert("Please enter a target account ID to trace the path.");
            return;
        }
        resetHighlights();
        try {
            const response = await fetch('/api/find-path', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ source: sourceId, target: targetId })
            });
            const path = await response.json();
            if (path.error || path.nodes.length === 0) {
                alert("No direct transaction path found between these accounts.");
                return;
            }

            const pathNodes = allNodes.get(path.nodes);
            pathNodes.forEach(node => {
                if (!visibleNodes.get(node.id)) {
                    visibleNodes.add(node);
                }
            });

            const nodeUpdates = path.nodes.map(id => ({ id: id, color: { border: 'var(--path-highlight-color)' }, borderWidth: 5 }));
            allNodes.update(nodeUpdates);
            visibleNodes.update(nodeUpdates);

            const edgeUpdates = [];
            path.edges.forEach(pathEdge => {
                const edgeInGraph = allEdges.get({ filter: e => (e.from === pathEdge.from && e.to === pathEdge.to) })[0];
                if (edgeInGraph) {
                    edgeUpdates.push({ id: edgeInGraph.id, width: 4, color: 'var(--path-highlight-color)' });
                }
            });
            allEdges.update(edgeUpdates);

        } catch (err) {
            console.error("Pathfinding fetch error:", err);
            alert("An error occurred while trying to find the path.");
        }
    }

    function resetHighlights() {
        const nodeUpdates = allNodes.map(node => ({id: node.id, color: node.group === 'Account' ? getColorFromScore(node.suspicion_score) : null, borderWidth: 3}));
        allNodes.update(nodeUpdates);
        visibleNodes.update(nodeUpdates);

        const edgeUpdates = allEdges.map(edge => ({id: edge.id, width: 1.5, color: '#cccccc'}));
        allEdges.update(edgeUpdates);
        network.unselectAll();
    }

    async function loadCaseDetails(accountId) {
        const statusSelect = document.getElementById('case-status-select');
        const notesHistory = document.getElementById('notes-history');
        notesHistory.innerHTML = '<em>Loading...</em>';
        try {
            const response = await fetch(`/api/case/${accountId}`);
            const data = await response.json();
            statusSelect.value = data.status;
            if (data.notes && data.notes.length > 0) {
                notesHistory.innerHTML = data.notes.map(note => `<p>${note}</p>`).join('');
            } else {
                notesHistory.innerHTML = '<em>No notes found for this case.</em>';
            }
        } catch (err) {
            notesHistory.innerHTML = '<em style="color: red;">Failed to load case details.</em>';
            console.error("Error loading case details:", err);
        }
    }

    async function saveCaseDetails(accountId) {
        const status = document.getElementById('case-status-select').value;
        const noteInput = document.getElementById('new-note-input');
        const newNote = noteInput.value.trim();
        try {
            const response = await fetch('/api/case', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ accountId, status, note: newNote })
            });
            if (!response.ok) throw new Error('Failed to save');
            noteInput.value = '';
            loadCaseDetails(accountId);
        } catch (err) {
            alert('Error saving case details. Please check the console.');
            console.error("Error saving case details:", err);
        }
    }

    function setupAlerts(alerts) {
        const alertBell = document.getElementById('alert-bell');
        const alertCount = document.getElementById('alert-count');
        const alertDropdown = document.getElementById('alert-dropdown');
        const alertList = document.getElementById('alert-list');
        alertCount.innerText = alerts.length;
        alertCount.style.display = 'flex';
        alertList.innerHTML = '';
        alerts.forEach(alert => {
            const li = document.createElement('li');
            li.innerHTML = `${alert.accountId} <span class="alert-score">${alert.suspicion_score.toFixed(2)}</span>`;
            li.onclick = () => {
                network.focus(alert.accountId, { scale: 1.5, animation: true });
                displayNodeInfo(alert.accountId);
                alertDropdown.style.display = 'none';
            };
            alertList.appendChild(li);
        });
        alertBell.onclick = (event) => {
            event.stopPropagation();
            const isVisible = alertDropdown.style.display === 'block';
            alertDropdown.style.display = isVisible ? 'none' : 'block';
        };
        document.body.addEventListener('click', () => {
            alertDropdown.style.display = 'none';
        });
    }

    drawGraph();
});