/** Bus kontrol dan API quotation. Semua jalur same-origin; tanpa kredensial TikTok. */

export function createBus({ channel = 'live', api = '/api', control = '/control' } = {}) {
  let cursor = 0;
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

    async sendCommand(command, payload = {}, source = 'lokal-console') {
      return request(control, {
        method: 'POST',
        body: JSON.stringify({ source, channel, command, payload }),
      });
    },

    async publishState(state) {
      try {
        await request(`${control}/state`, {
          method: 'POST',
          body: JSON.stringify({ channel, state }),
        });
        offline = false;
      } catch {
        offline = true;
      }
    },

    async readState() {
      try {
        return await request(`${control}/state?channel=${encodeURIComponent(channel)}`);
      } catch {
        return {};
      }
    },

    async recommendations(keyword) {
      return request(`${api}/recommendations?keyword=${encodeURIComponent(keyword)}`);
    },

    async createQuote(body) {
      return request(`${api}/quote`, { method: 'POST', body: JSON.stringify(body) });
    },

    async health() {
      return request(`${api}/health`);
    },
  };
}
