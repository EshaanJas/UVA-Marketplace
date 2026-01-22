(function() {
  let currentChat = null;
  let pollInterval = null;
  let currentListingId = null;

  const $ = s => document.querySelector(s);
  const $$ = s => document.querySelectorAll(s);

  const timeAgo = iso => {
    const diff = Date.now() - new Date(iso).getTime();
    const sec = Math.floor(diff / 1000);
    if (sec < 60) return sec + 's';
    const min = Math.floor(sec / 60);
    if (min < 60) return min + 'm';
    const h = Math.floor(min / 60);
    if (h < 24) return h + 'h';
    return Math.floor(h / 24) + 'd';
  };

  const getCsrfToken = () => 
    $('input[name="csrfmiddlewaretoken"]')?.value ||
    $('meta[name="csrf-token"]')?.content ||
    document.cookie.match(/csrftoken=([^;]+)/)?.[1] || '';

  function openModal(username, listingId) {
    const modal = $('#message-modal');
    const form = $('#message-form');
    const recipient = $('#msg-recipient');
    const listingInput = $('#msg-listing-id');
    
    if (!modal || !form || !recipient) return;
    
    recipient.value = username;
    // set listing id if present (modal contains hidden input)
    if (listingInput) {
      listingInput.value = listingId ? String(listingId) : '';
    }
    form.action = `/messaging/send/${encodeURIComponent(username)}/`;
    modal.classList.remove('hidden');
    modal.classList.add('flex');
    $('#msg-body')?.focus();
  }

  function closeModal() {
    $('#message-modal')?.classList.add('hidden');
    $('#message-modal')?.classList.remove('flex');
  }

  function showToast(msg) {
    const toast = document.createElement('div');
    toast.className = 'fixed bottom-6 right-6 bg-gray-900 text-white px-4 py-2 rounded-md shadow z-50';
    toast.textContent = msg;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 2300);
  }

  async function loadConversations() {
    const container = $('#chat-previews');
    if (!container) return;

    try {
      const res = await fetch('/messaging/api/conversations/', {
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
      });
      
      if (!res.ok) return;
      const conversations = await res.json();
      console.debug('[Messaging] loadConversations: payload', conversations);
      
      if (!currentChat) {
        container.innerHTML = conversations.length ? '' : 
          '<div class="p-3 text-sm text-gray-500">No conversations yet</div>';
      }
      
      conversations.forEach(conv => {
        const existing = container.querySelector(`[data-username="${conv.username}"]`);
        const unreadCount = Number(conv.unread_count || 0);
        if (existing) {
          // update last message + timestamp using current markup (prefer .last-msg)
          const lastEl = existing.querySelector('.last-msg') || existing.querySelector('.text-xs.text-gray-400.truncate') || existing.querySelector('.text-xs.text-gray-500');
          if (lastEl) {
            lastEl.textContent = conv.last_message || '';
            lastEl.classList.add('last-msg');
          }
          const timeEl = existing.querySelector('.time-el') || existing.querySelector('.text-xs.text-gray-400.ml-3') || existing.querySelector('.text-xs.text-gray-400');
          if (timeEl) timeEl.textContent = timeAgo(conv.timestamp);
          existing.dataset.listingId = conv.listing_id || '';

          // update/unify unread badge: append into the header right-side container
          const top = existing.querySelector('.flex.items-center.justify-between');
          const rightContainer = top ? (top.querySelector('.flex.items-center') || top) : existing;
          let badge = existing.querySelector('.unread-badge');
          if (!badge) {
            badge = document.createElement('span');
            badge.className = 'unread-badge';
            badge.setAttribute('aria-hidden', 'true');
            rightContainer.appendChild(badge);
          }

          // Apply unread state: blue dot + bold preview text when unread
          if (unreadCount > 0) {
            existing.classList.add('conversation-unread');
            badge.classList.remove('read');
            badge.classList.add('unread');
            badge.textContent = ''; // dot only
            if (lastEl) {
              lastEl.classList.add('font-semibold');
              try {
                lastEl.style.color = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#2563eb';
              } catch(e){}
            }
          } else {
            existing.classList.remove('conversation-unread');
            badge.classList.remove('unread');
            badge.classList.add('read');
            badge.textContent = '';
            if (lastEl) {
              lastEl.classList.remove('font-semibold');
              lastEl.style.color = '';
            }
          }
        } else if (!currentChat) {
          const div = document.createElement('div');
          // add conversation-unread class for visual emphasis when unread
          div.className = `p-3 border-b border-gray-100 dark:border-gray-800 cursor-pointer hover:bg-gray-50 ${unreadCount > 0 ? 'conversation-unread' : ''}`;
          div.dataset.username = conv.username;
          div.dataset.listingId = conv.listing_id || '';
          const thumb = conv.listing_thumbnail_url || 'https://via.placeholder.com/120x90';
          const price = conv.listing_price ? `$${conv.listing_price}` : '';
          div.innerHTML = `
            <div class="flex items-center justify-between">
              <div class="flex items-center min-w-0 gap-3">
                <img src="${conv.avatar}" alt="${conv.username} avatar" class="h-8 w-8 rounded-full object-cover">
                <div class="min-w-0">
                  <strong class="text-sm">${conv.username}</strong>
                </div>
              </div>
              <div class="flex items-center">
                <div class="text-xs text-gray-400 mr-2 time-el">${timeAgo(conv.timestamp)}</div>
                <span class="unread-badge ${unreadCount > 0 ? 'unread' : 'read'}" aria-hidden="true"></span>
              </div>
            </div>
    
            <div class="last-msg text-xs text-gray-400 truncate mt-2">${conv.last_message || ''}</div>
          `;
          div.addEventListener('click', () => openChat(conv.username, conv.listing_id));
          container.appendChild(div);
          // ensure newly-created preview shows bold last-msg when unread
          if (unreadCount > 0) {
            const lastElNew = div.querySelector('.last-msg');
            if (lastElNew) {
              lastElNew.classList.add('font-semibold');
              try {
                lastElNew.style.color = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#2563eb';
              } catch(e){}
            }
          }
        }
      });

      // Enforce visual state for previews (defensive, helps when other scripts/CSS interfere)
      try {
        Array.from(container.querySelectorAll('[data-username]')).forEach(el => {
          const badge = el.querySelector('.unread-badge');
          const last = el.querySelector('.last-msg') || el.querySelector('.last-msg');
          const unread = badge && badge.classList.contains('unread');
          if (unread) {
            el.classList.add('conversation-unread');
            if (last) {
              last.classList.add('font-semibold');
              try {
                last.style.color = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#2563eb';
              } catch(e){}
            }
            if (badge) {
              badge.textContent = '';
              try {
                badge.style.background = getComputedStyle(document.documentElement).getPropertyValue('--accent')?.trim() || '#2563eb';
                badge.style.width = '10px';
                badge.style.height = '10px';
                badge.style.padding = '0';
                badge.style.borderRadius = '9999px';
                badge.style.boxShadow = '0 0 0 6px rgba(37,99,235,0.06)';
              } catch(e){}
            }
          } else {
            el.classList.remove('conversation-unread');
            if (last) {
              last.classList.remove('font-semibold');
              last.style.color = '';
            }
            if (badge) {
              badge.textContent = '';
              try {
                badge.style.background = '#9ca3af';
                badge.style.width = '8px';
                badge.style.height = '8px';
                badge.style.padding = '0';
                badge.style.borderRadius = '9999px';
                badge.style.boxShadow = 'none';
              } catch(e){}
            }
          }
        });
      } catch(e) {
        console.debug('[Messaging] defensive DOM enforcement failed', e);
      }

    } catch (err) {
      console.error('Failed to load conversations:', err);
    }
  }

  async function openChat(username, listingId) {
      const previews = $('#chat-previews');
      if (!previews) return;
  
      if (pollInterval) clearInterval(pollInterval);
      currentChat = username;
      currentListingId = listingId || null;
  
      previews.innerHTML = '<div class="p-3 text-sm text-gray-500">Loading...</div>';
  
      try {
        const res = await fetch(`/messaging/api/conversations/${encodeURIComponent(username)}/`, {
          headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        
        if (!res.ok) throw new Error('Network error');
        const messages = await res.json();
        
        renderChat(username, messages);
        // refresh conversation list to clear unread indicators (server marks as read)
        loadConversations();
        startPolling(username);
      } catch (err) {
        console.error('Failed to load chat:', err);
        previews.innerHTML = '<div class="p-3 text-sm text-red-500">Failed to load</div>';
      }
    }

  function renderChat(username, messages) {
    const previews = $('#chat-previews');
    if (!previews) return;

    // determine partner avatar from messages (fallback to default)
    const partnerAvatar = (messages && messages.find(m => m.from !== window.USERNAME)?.sending_user_avatar) || '/static/img/avatar-default.svg';
    // We show the listing card below the header when present, so keep the header label generic to avoid duplication
    const headerListing = (messages && messages.find(m => m.listing_title)) || null;
    const headerInfo = '<div id="chat-header-default" class="text-xs text-gray-500">Conversation</div>';

    const listingCardHtml = headerListing ? `
      <div class="chat-listing-card p-3 border-b border-gray-100 dark:border-gray-800 flex gap-3 items-start" data-listing-id="${headerListing.listing_id}">
        <a href="/listings/${headerListing.listing_id}/" class="flex-shrink-0">
          <img src="${headerListing.listing_thumbnail_url || 'https://via.placeholder.com/120x90'}" alt="${headerListing.listing_title || 'Listing image'}" class="w-[120px] h-[90px] object-cover rounded-md border">
        </a>
        <div class="min-w-0">
          <a href="/listings/${headerListing.listing_id}/" class="block font-medium text-sm text-primary hover:underline truncate">${headerListing.listing_title}</a>
          <div class="text-xs text-gray-500 mt-1">${headerListing.listing_price ? `$${headerListing.listing_price}` : ''}</div>
          <div class="mt-2"><a href="/listings/${headerListing.listing_id}/" target="_blank" rel="noopener" class="text-xs text-primary hover:underline">View listing</a></div>
        </div>
      </div>
    ` : '';

    previews.innerHTML = `
      <div class="p-2 border-b border-gray-100 dark:border-gray-800 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <img src="${partnerAvatar}" alt="${username} avatar" class="h-8 w-8 rounded-full object-cover">
          <div>
            <strong class="text-sm">${username}</strong>
            ${headerInfo}
          </div>
        </div>
        <button id="back-to-previews" class="text-xs text-gray-500 hover:text-gray-700">Back</button>
      </div>
      ${listingCardHtml}
      <div class="flex-1 overflow-hidden">
        <div id="chat-message-list" class="p-3 overflow-y-auto space-y-2" style="max-height: 12rem;"></div>
      </div>
      <div class="p-2 border-t border-gray-100 dark:border-gray-800">
        <form id="chat-send-form" class="flex gap-2">
          <input type="text" id="chat-input" class="flex-1 px-2 py-1 border rounded-md text-sm" placeholder="Write a message..." autocomplete="off">
          <button type="submit" class="px-3 py-1 bg-primary text-white rounded-md text-sm hover:bg-primary/90">Send</button>
        </form>
      </div>
    `;

    const list = $('#chat-message-list');
    messages.forEach(msg => appendMessage(list, msg));
    
    setupMessageForm(username);
    setupBackButton();
    
    // If no listing was present in messages, attempt to fetch conversation metadata to show a header link
    if (!headerListing) {
      fetch('/messaging/api/conversations/', { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
        .then(r => r.ok ? r.json() : null)
        .then(convos => {
          if (!convos) return;
          const meta = convos.find(c => c.username === username && c.listing_title);
          if (meta) {
            const headerEl = document.querySelector('#chat-previews .p-2 > div > div:nth-child(2)');
            if (headerEl) {
              headerEl.querySelector('.text-xs')?.remove?.();
              const a = document.createElement('a');
              a.href = `/listings/${meta.listing_id}/`;
              a.className = 'text-xs text-primary hover:underline';
              a.textContent = meta.listing_title;
              headerEl.appendChild(a);
            }
          }
        })
        .catch(() => {});
    }
    
    setTimeout(() => {
      if (list) list.scrollTop = list.scrollHeight;
    }, 100);
  }

  function appendMessage(list, msg) {
    if (!list) return;
    try { console.debug('[Messaging] appendMessage:', msg); } catch(e){}
    
    const isOwn = msg.from === window.USERNAME;
    const bubbleRow = document.createElement('div');
    bubbleRow.className = `flex items-end ${isOwn ? 'justify-end' : 'justify-start'}`;

    const bubbleWrap = document.createElement('div');
    bubbleWrap.className = isOwn ? 'text-right' : 'text-left';

    const bubble = document.createElement('div');
    bubble.className = isOwn
      ? 'inline-block px-3 py-2 rounded-md bg-primary text-white text-sm max-w-[75%]'
      : 'inline-block px-3 py-2 rounded-md bg-gray-100 dark:bg-gray-800 text-sm max-w-[75%]';
    bubble.textContent = msg.body;
    bubble.dataset.messageId = msg.id;

    const meta = document.createElement('div');
    meta.className = 'text-xs text-gray-400 mt-1';
    meta.textContent = timeAgo(msg.timestamp);

    // if message has a listing link, add small link under message
    if (msg.listing_id) {
      const linkWrap = document.createElement('div');
      linkWrap.className = 'mt-2 text-xs';
      const a = document.createElement('a');
      a.href = `/listings/${msg.listing_id}/`;
      a.target = '_blank';
      a.rel = 'noopener';
      a.className = 'text-primary hover:underline';
      a.textContent = 'View listing';
      linkWrap.appendChild(a);
      bubble.appendChild(linkWrap);
    }

    bubbleWrap.appendChild(bubble);
    bubbleWrap.appendChild(meta);

    // prepend avatar for incoming messages
    if (!isOwn) {
      const avatar = document.createElement('img');
      const avatarSrc = msg.sending_user_avatar || '/static/img/avatar-default.svg';
      avatar.src = avatarSrc;
      avatar.alt = `${msg.from} avatar`;
      avatar.className = 'h-8 w-8 rounded-full object-cover mr-2';
      const container = document.createElement('div');
      container.className = 'flex items-start';
      container.appendChild(avatar);
      container.appendChild(bubbleWrap);
      bubbleRow.appendChild(container);
    } else {
      bubbleRow.appendChild(bubbleWrap);
    }

    list.appendChild(bubbleRow);
  }

  function setupMessageForm(username) {
    const form = $('#chat-send-form');
    const list = $('#chat-message-list');
    if (!form || !list) return;

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      
      const input = $('#chat-input');
      if (!input || !input.value.trim()) return;
      
      const text = input.value.trim();
      input.value = '';
      
      const tempId = 'temp-' + Date.now();
      const optimisticMsg = {
        id: tempId,
        from: window.USERNAME,
        sending_user_avatar: window.USER_AVATAR || '/static/img/avatar-default.svg',
        body: text,
        timestamp: new Date().toISOString()
      };
      
      appendMessage(list, optimisticMsg);
      list.scrollTop = list.scrollHeight;
      
      try {
        const fd = new FormData();
        fd.append('body', text);
        if (currentListingId) fd.append('listing_id', String(currentListingId));
        
        const res = await fetch(`/messaging/send/${encodeURIComponent(username)}/`, {
          method: 'POST',
          body: fd,
          headers: { 'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': getCsrfToken() },
          credentials: 'same-origin'
        });
        
        if (!res.ok) throw new Error('Send failed');
        
        const data = await res.json();
        
        const optimisticBubble = list.querySelector(`[data-message-id="${tempId}"]`);
        if (optimisticBubble) {
          optimisticBubble.dataset.messageId = data.id;
        }
        
        showToast('Message sent');
        
      } catch (err) {
        showToast('Send failed');
        console.error('Send error:', err);
      }
    });
  }

  function setupBackButton() {
    const back = $('#back-to-previews');
    if (!back) return;
    
    back.addEventListener('click', () => {
      if (pollInterval) clearInterval(pollInterval);
      currentChat = null;
      loadConversations();
    });
  }

  function startPolling(username) {
    if (pollInterval) clearInterval(pollInterval);
    
    pollInterval = setInterval(async () => {
      if (!currentChat || currentChat !== username) return;
      
      try {
        const res = await fetch(`/messaging/api/conversations/${encodeURIComponent(username)}/`, {
          headers: { 'X-Requested-With': 'XMLHttpRequest' }
        });
        
        if (!res.ok) return;
        
        const messages = await res.json();
        console.debug('[Messaging] polled messages for', username, messages);
        const list = $('#chat-message-list');
        if (!list) return;
        
        const existingIds = new Set(
          Array.from(list.querySelectorAll('[data-message-id]'))
            .map(el => el.dataset.messageId)
            .filter(id => !id.startsWith('temp-'))
        );
        
        let hasNew = false;
        
        messages.forEach(msg => {
          if (!existingIds.has(String(msg.id))) {
            if (msg.from !== window.USERNAME) {
              appendMessage(list, msg);
              hasNew = true;
            }
          }
        });
        
        if (hasNew) {
          list.scrollTop = list.scrollHeight;
          loadConversations();
        }
        
      } catch (err) {
        console.error('Poll error:', err);
      }
    }, 1000);
  }

  function startConversationUpdater() {
    setInterval(() => {
      if ($('#chat-bar')?.style.display !== 'none') {
        loadConversations();
      }
    }, 2000);
  }

  document.addEventListener('DOMContentLoaded', () => {
    $$('.message-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const seller = btn.dataset.seller || btn.getAttribute('data-seller');
        const listingId = btn.dataset.listingId || btn.getAttribute('data-listing-id');
        if (seller) openModal(seller, listingId);
      });
    });

    $('#msg-close')?.addEventListener('click', closeModal);
    $('#msg-cancel')?.addEventListener('click', closeModal);
    $('#message-modal')?.addEventListener('click', (e) => {
      if (e.target === e.currentTarget) closeModal();
    });

    const modalForm = $('#message-form');
    if (modalForm) {
      modalForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const fd = new FormData(modalForm);
        
        try {
          const res = await fetch(modalForm.action, {
            method: 'POST',
            body: fd,
            headers: { 'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': getCsrfToken() },
            credentials: 'same-origin'
          });
          
          const data = await res.json();
          closeModal();
          showToast('Message sent');
          loadConversations();
        } catch (err) {
          showToast('Send failed');
          console.error(err);
        }
      });
    }

    const chatBar = $('#chat-bar');
    const chatPreviews = $('#chat-previews');
    const chatToggle = $('#chat-bar-toggle');
    const COLLAPSED_KEY = 'chat_bar_collapsed';

    function setCollapsed(collapsed) {
      if (!chatBar || !chatPreviews) return;
      chatPreviews.style.display = collapsed ? 'none' : '';
      const btn = $('#chat-bar-toggle');
      if (btn) {
        btn.textContent = collapsed ? '+' : '-';
        btn.setAttribute('aria-expanded', String(!collapsed));
      }
      chatBar.setAttribute('aria-hidden', String(collapsed));
      localStorage.setItem(COLLAPSED_KEY, collapsed ? '1' : '0');
    }

    setCollapsed(localStorage.getItem(COLLAPSED_KEY) === '1');

    chatToggle?.addEventListener('click', (e) => {
      e.stopPropagation();
      setCollapsed(localStorage.getItem(COLLAPSED_KEY) !== '1');
    });

    const chatHeader = chatBar?.querySelector('.p-2.border-b');
    if (chatHeader) {
      chatHeader.style.cursor = 'pointer';
      chatHeader.addEventListener('click', (e) => {
        if (e.target.closest('#chat-bar-toggle') || e.target.closest('#chat-bar-close')) return;
        setCollapsed(localStorage.getItem(COLLAPSED_KEY) !== '1');
      });
    }

    $('#chat-bar-close')?.addEventListener('click', (e) => {
      e.stopPropagation();
      if (pollInterval) clearInterval(pollInterval);
      currentChat = null;
      chatBar.style.display = 'none';
      $('#chat-launcher').style.display = 'flex';
      $('#chat-launcher').setAttribute('aria-hidden', 'false');
      localStorage.setItem(COLLAPSED_KEY, '0');
    });

    const launcher = $('#chat-launcher');
    if (launcher) {
      launcher.style.display = chatBar?.style.display === 'none' ? 'flex' : 'none';
      launcher.setAttribute('aria-hidden', chatBar?.style.display === 'none' ? 'false' : 'true');
      
      launcher.addEventListener('click', (e) => {
        e.stopPropagation();
        chatBar.style.display = '';
        setCollapsed(false);
        launcher.style.display = 'none';
        launcher.setAttribute('aria-hidden', 'true');
      });
    }

    $('#chat-bar-label')?.addEventListener('click', (e) => {
      e.stopPropagation();
      setCollapsed(false);
      $('#chat-launcher').style.display = 'none';
      $('#chat-launcher').setAttribute('aria-hidden', 'true');
    });

    loadConversations();
    startConversationUpdater();
  });

  window.MessagingUI = {
    openModal,
    closeModal,
    openConversation: openChat
  };
})();