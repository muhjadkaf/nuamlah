/** Bus kontrol dan API quotation. Semua jalur same-origin; tanpa kredensial TikTok. */

export function createBus({
  channel = 'live',
  api = '/api',
  control = '/control',
  stateMode = 'nested', // 'nested' = {channel,state}, 'flat' = field state di top-level
  cursorStart = 0,      // -1 dipakai bus Alkaff agar tidak replay perintah lama
  source = 'lokal-console',
} = {}) {
  let cursor = cursorStart;
  let offline = false;

  async function request(path, options = {}) {
    const response = await fetch(path, {
      ...options,
      headers: options.body ? { 'Content-Type': 'application/json', ...(options.headers ?? {}) } : options.headers,
    });
    if (!response.ok) throw new Error(`${response.status} ${path}`);
    return response.json();
  }

  return {
    get offline() { return offline; },

    async pollCommands() {
      try {
        const data = await request(`${control}?channel=${encodeURIComponent(channel)}&since=${cursor}`);
        offline = false;
        cursor = data.cursor ?? cursor;
        return data.commands ?? [];
      } catch {
        offline = true;
        return [];
      }
    },

    async sendCommand(command, payload = {}, commandSource = source) {
      return request(control, {
        method: 'POST',
        body: JSON.stringify({ source: commandSource, channel, command, payload }),
      });
    },

    async publishState(state) {
      const body = stateMode === 'flat' ? { channel, ...state } : { channel, state };
      try {
        await request(`${control}/state`, {
          method: 'POST',
          body: JSON.stringify(body),
        });
        offline = false;
      } catch {
        offline = true;
      }
    },

    async readState() {
      try {
        const data = await request(`${control}/state?channel=${encodeURIComponent(channel)}`);
        return stateMode === 'flat' ? (data.state ?? {}) : data;
      } catch {
        return {};
      }
    },

    async recommendations(keyword) {
      return request(`${api}/recommendations?keyword=${encodeURIComponent(keyword)}`);
    },

    /** Kirim detail quotation penuh supaya server host apa pun bisa menyimpannya. */
    async createQuote(body) {
      return request(`${api}/quote`, { method: 'POST', body: JSON.stringify(body) });
    },

    async health() {
      return request(`${api}/health`);
    },
  };
}
