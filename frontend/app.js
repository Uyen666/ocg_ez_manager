const { createApp, ref, computed, onMounted, onUnmounted } = Vue;

createApp({
  setup() {
    // Navigation & State
    const currentTab = ref('scanner');
    const wsConnected = ref(false);
    let ws = null;

    // Scanner State
    const videoFeedUrl = ref('/api/scanner/video_feed');
    const multiMode = ref(false);
    const autoScan = ref(true);
    const searchQuery = ref('');
    const recentAdded = ref([]);

    // Storage Location State
    const containers = ref([]);
    const selectedStorageId = ref('binder_staples');
    const currentPageNum = ref(1);
    const currentSlotNum = ref(1);

    // Modal State
    const activeCandidate = ref(null);

    // Inventory & Binder View State
    const allInventory = ref([]);
    const activeBinderId = ref('binder_staples');
    const viewPageNum = ref(1);

    // Deck Analyzer State
    const ydkText = ref('');
    const selectedStrategy = ref('LOWEST_RARITY');
    const deckResult = ref(null);

    // Web Audio Sound Generator for "Beep"
    const playBeep = (freq = 880, type = 'sine', duration = 0.12) => {
      try {
        const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = type;
        osc.frequency.value = freq;
        gain.gain.setValueAtTime(0.2, audioCtx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + duration);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start();
        osc.stop(audioCtx.currentTime + duration);
      } catch (e) {
        console.warn('Audio not available', e);
      }
    };

    const currentContainerName = computed(() => {
      const c = containers.value.find(item => item.storage_id === selectedStorageId.value);
      return c ? c.name : selectedStorageId.value;
    });

    // API Calls
    const fetchContainers = async () => {
      try {
        const res = await fetch('/api/inventory/containers');
        if (res.ok) {
          containers.value = await res.json();
          if (containers.value.length > 0 && !selectedStorageId.value) {
            selectedStorageId.value = containers.value[0].storage_id;
            activeBinderId.value = containers.value[0].storage_id;
          }
        }
      } catch (e) {
        console.error(e);
      }
    };

    const fetchInventory = async () => {
      try {
        const res = await fetch('/api/inventory');
        if (res.ok) {
          allInventory.value = await res.json();
        }
      } catch (e) {
        console.error(e);
      }
    };

    // WebSocket Management
    const initWebSocket = () => {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const wsUrl = `${protocol}//${window.location.host}/api/scanner/ws`;
      ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        wsConnected.value = true;
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === 'CARD_DETECTED' && msg.data) {
            activeCandidate.value = msg.data;
            playBeep(750, 'triangle', 0.15);
          }
        } catch (e) {
          console.error('WS Parse Error', e);
        }
      };

      ws.onclose = () => {
        wsConnected.value = false;
        setTimeout(initWebSocket, 2000);
      };
    };

    // Scanner Actions
    const triggerManualScan = async () => {
      try {
        const res = await fetch('/api/scanner/trigger_scan', { method: 'POST' });
        if (res.ok) {
          activeCandidate.value = await res.json();
          playBeep(880, 'sine', 0.15);
        }
      } catch (e) {
        console.error(e);
      }
    };

    const toggleMultiMode = async () => {
      multiMode.value = !multiMode.value;
      await fetch(`/api/scanner/set_mode?multi_mode=${multiMode.value}&auto_scan=${autoScan.value}`, { method: 'POST' });
    };

    const toggleAutoScan = async () => {
      autoScan.value = !autoScan.value;
      await fetch(`/api/scanner/set_mode?multi_mode=${multiMode.value}&auto_scan=${autoScan.value}`, { method: 'POST' });
    };

    const triggerSearchScan = async () => {
      if (!searchQuery.value.trim()) return;
      try {
        const res = await fetch(`/api/cards/search?q=${encodeURIComponent(searchQuery.value.trim())}`);
        if (res.ok) {
          const data = await res.json();
          if (data.length > 0) {
            const item = data[0];
            activeCandidate.value = {
              passcode: item.passcode,
              name_ja: item.name_ja,
              name_zh: item.name_zh,
              set_code: item.set_code || 'RC04-JP009',
              candidate_rarities: item.rarities || ['N', 'SR', 'UR', 'SER', 'QCSER'],
              confidence: 1.0
            };
            playBeep(880, 'sine', 0.12);
            searchQuery.value = '';
          }
        }
      } catch (e) {
        console.error(e);
      }
    };

    const selectRarityAndAdd = async (rarity) => {
      if (!activeCandidate.value) return;

      const payload = {
        passcode: activeCandidate.value.passcode,
        set_code: activeCandidate.value.set_code,
        rarity: rarity,
        storage_id: selectedStorageId.value,
        page_num: currentPageNum.value,
        slot_num: currentSlotNum.value,
        quantity: 1
      };

      try {
        const res = await fetch('/api/inventory/quick-add', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload)
        });

        if (res.ok) {
          const addedItem = await res.json();
          recentAdded.value.unshift(addedItem);
          playBeep(1200, 'sine', 0.18); // Success high chime

          // Increment slot number (1~9), jump to next page if 9 is reached
          if (currentSlotNum.value >= 9) {
            currentSlotNum.value = 1;
            currentPageNum.value += 1;
          } else {
            currentSlotNum.value += 1;
          }

          fetchInventory();
          closeModal();
        }
      } catch (e) {
        console.error(e);
      }
    };

    const closeModal = () => {
      activeCandidate.value = null;
    };

    const deleteItem = async (itemId) => {
      if (!confirm('確定要從實體庫存中移除此卡片嗎？')) return;
      try {
        const res = await fetch(`/api/inventory/${itemId}`, { method: 'DELETE' });
        if (res.ok) {
          fetchInventory();
        }
      } catch (e) {
        console.error(e);
      }
    };

    // 9-Pocket Visualizer Helper
    const getCardInSlot = (slot) => {
      return allInventory.value.find(item => 
        item.storage_id === activeBinderId.value &&
        item.page_num === viewPageNum.value &&
        item.slot_num === slot
      );
    };

    // Deck Analyzer
    const loadSampleDeck = (type) => {
      if (type === 'staples') {
        ydkText.value = `#created by OCG EZ Manager
#main
14558127
14558127
14558127
23434538
23434538
23434538
24224830
24224830
65681983
10045474
10045474
10045474
27204311
29301450
97268402
97268402
34507039
#extra
29301450
!side`;
      } else if (type === 'tenpai') {
        ydkText.value = `#created by Tenpai Sample
#main
14558127
14558127
14558127
23434538
23434538
23434538
10045474
10045474
10045474
24224830
24224830
27204311
34507039
#extra
29301450
!side`;
      }
      analyzeDeck();
    };

    const analyzeDeck = async () => {
      if (!ydkText.value.trim()) return;
      try {
        const res = await fetch('/api/deck/analyze', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            deck_name: '我的競技牌組',
            ydk_content: ydkText.value,
            strategy: selectedStrategy.value
          })
        });

        if (res.ok) {
          deckResult.value = await res.json();
          playBeep(990, 'sine', 0.15);
        }
      } catch (e) {
        console.error(e);
      }
    };

    const copyBorrowList = () => {
      if (!deckResult.value) return;
      navigator.clipboard.writeText(deckResult.value.export_borrow_text);
      alert('✅ 缺卡清單已成功複製至剪貼簿！可直接貼給牌友或卡店。');
    };

    // Keyboard Hotkey Listener
    const handleKeyDown = (e) => {
      // If modal is active
      if (activeCandidate.value) {
        const rarities = activeCandidate.value.candidate_rarities;
        if (e.key >= '1' && e.key <= '5') {
          const idx = parseInt(e.key) - 1;
          if (idx < rarities.length) {
            e.preventDefault();
            selectRarityAndAdd(rarities[idx]);
          }
        } else if (e.key === 'Escape') {
          e.preventDefault();
          closeModal();
        } else if (e.key === 'Enter') {
          e.preventDefault();
          if (rarities.length > 0) {
            selectRarityAndAdd(rarities[0]);
          }
        }
        return;
      }

      // If in scanner tab and not typing in an input
      if (currentTab.value === 'scanner' && e.target.tagName !== 'INPUT' && e.target.tagName !== 'TEXTAREA') {
        if (e.code === 'Space') {
          e.preventDefault();
          triggerManualScan();
        } else if (e.key === 'm' || e.key === 'M') {
          e.preventDefault();
          toggleMultiMode();
        }
      }
    };

    const handleVideoError = () => {
      // Re-trigger feed reload if interrupted
      setTimeout(() => {
        videoFeedUrl.value = `/api/scanner/video_feed?t=${Date.now()}`;
      }, 3000);
    };

    onMounted(() => {
      fetchContainers();
      fetchInventory();
      initWebSocket();
      window.addEventListener('keydown', handleKeyDown);
    });

    onUnmounted(() => {
      window.removeEventListener('keydown', handleKeyDown);
      if (ws) ws.close();
    });

    return {
      currentTab,
      wsConnected,
      videoFeedUrl,
      multiMode,
      autoScan,
      searchQuery,
      recentAdded,
      containers,
      selectedStorageId,
      currentPageNum,
      currentSlotNum,
      currentContainerName,
      activeCandidate,
      allInventory,
      activeBinderId,
      viewPageNum,
      ydkText,
      selectedStrategy,
      deckResult,
      triggerManualScan,
      toggleMultiMode,
      toggleAutoScan,
      triggerSearchScan,
      selectRarityAndAdd,
      closeModal,
      deleteItem,
      getCardInSlot,
      loadSampleDeck,
      analyzeDeck,
      copyBorrowList,
      handleVideoError
    };
  }
}).mount('#app');
