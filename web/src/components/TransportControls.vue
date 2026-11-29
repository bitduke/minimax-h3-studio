<script setup>
import { computed, ref } from 'vue'
import { PhCertificate, PhDownloadSimple, PhLockSimple, PhLockSimpleOpen } from '@phosphor-icons/vue'

const props = defineProps({ transport: Object })

const dialog = ref(null)
const isHttps = typeof window !== 'undefined' && window.location.protocol === 'https:'
const enabled = computed(() => !!props.transport?.https_port)

function originFor(protocol, port) {
  if (typeof window === 'undefined' || !port) return ''
  const host = window.location.hostname
  const formattedHost = host.includes(':') ? `[${host}]` : host
  const defaultPort = protocol === 'https:' ? 443 : 80
  const portPart = Number(port) === defaultPort ? '' : `:${port}`
  return `${protocol}//${formattedHost}${portPart}${window.location.pathname}${window.location.search}${window.location.hash}`
}

const httpsUrl = computed(() => originFor('https:', props.transport?.https_port))
const httpUrl = computed(() => originFor('http:', props.transport?.http_port))
const caUrl = computed(() => props.transport?.ca_url || '/ca.crt')
</script>

<template>
  <div v-if="enabled" class="transport">
    <template v-if="!isHttps">
      <button
        type="button"
        class="btn transport-btn"
        title="Install the local Root CA certificate to trust HTTPS"
        @click="dialog?.showModal()"
      >
        <PhCertificate :size="13" />
        <span>CA</span>
      </button>
      <a class="btn transport-btn" :href="httpsUrl" title="Switch to HTTPS">
        <PhLockSimple :size="13" />
        <span>HTTPS</span>
      </a>
    </template>
    <a v-else class="btn transport-btn" :href="httpUrl" title="Switch to HTTP">
      <PhLockSimpleOpen :size="13" />
      <span>HTTP</span>
    </a>

    <dialog ref="dialog" class="cert-dialog" aria-labelledby="cert-dialog-title" @click.self="dialog?.close()">
      <div class="cert-body">
        <h2 id="cert-dialog-title">Trust local HTTPS certificate</h2>
        <p class="intro">
          Install this server's local Root CA once on your device so HTTPS opens without warnings and iOS enables Save to Photos for videos.
        </p>
        <ol class="steps">
          <li>Tap <strong>Download Root CA</strong> below in Safari and allow the profile download.</li>
          <li>On iPhone / iPad: open <strong>Settings → Profile Downloaded → Install</strong>.</li>
          <li>Then open <strong>Settings → General → About → Certificate Trust Settings</strong> and enable full trust for <em>MiniMax-H3 Studio Local CA</em>.</li>
        </ol>
        <div class="cert-actions">
          <button type="button" class="btn" @click="dialog?.close()">Close</button>
          <a class="btn" :href="httpsUrl">
            <PhLockSimple :size="15" />Open HTTPS
          </a>
          <a class="btn primary" :href="caUrl">
            <PhDownloadSimple :size="15" />Download Root CA
          </a>
        </div>
      </div>
    </dialog>
  </div>
</template>

<style scoped>
.transport {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex: none;
}
.transport-btn {
  padding: 3px 9px;
  font-size: 11.5px;
  gap: 4px;
  color: var(--text-2);
}

.cert-dialog {
  width: min(440px, calc(100vw - 32px));
  padding: 0;
  border: 1px solid var(--line);
  border-radius: var(--r-card);
  box-shadow: var(--shadow);
  background: var(--surface);
  color: var(--text);
}
.cert-dialog::backdrop { background: rgb(0 0 0 / 48%); }
.cert-body { display: grid; gap: 12px; padding: 20px; }
h2 { margin: 0; font-size: 17px; }
.intro { margin: 0; font-size: 13px; color: var(--text-2); line-height: 1.5; }
.steps {
  margin: 0;
  padding-left: 18px;
  display: grid;
  gap: 6px;
  font-size: 13px;
  color: var(--text);
  line-height: 1.5;
}
.cert-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 4px;
}

@media (max-width: 700px) {
  .transport { gap: 4px; }
  .transport-btn { padding: 3px 7px; font-size: 11px; }
}
</style>
