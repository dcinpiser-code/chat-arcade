<script setup lang="ts">
import { computed } from 'vue'

export interface FleetAvatarSpec {
  hair?: string
  hair_color?: string
  outfit?: string
  hat?: string
  expr?: string
  prop?: string
}

const props = withDefaults(
  defineProps<{
    avatar?: FleetAvatarSpec
    guardLevel?: number | null
    action?: string
    speaking?: boolean
    size?: number
    facing?: 'left' | 'right'
  }>(),
  {
    avatar: () => ({}),
    guardLevel: null,
    action: 'idle',
    speaking: false,
    size: 118,
    facing: 'right',
  },
)

const hair = computed(() => props.avatar?.hair || 'short')
const hairColor = computed(() => props.avatar?.hair_color || '#7CD4FD')
const outfit = computed(() => props.avatar?.outfit || 'captain')
const hat = computed(() => props.avatar?.hat || 'none')
const expr = computed(() => props.avatar?.expr || 'smile')
const propItem = computed(() => props.avatar?.prop || 'lightstick')

const outfitColors = computed(() => {
  const map: Record<string, { main: string; trim: string; accent: string }> = {
    captain: { main: '#1E3A5F', trim: '#F3D08B', accent: '#38BDF8' },
    hoodie: { main: '#312E81', trim: '#A5B4FC', accent: '#F472B6' },
    suit: { main: '#18181B', trim: '#FDE68A', accent: '#EF4444' },
    pajama: { main: '#FBCFE8', trim: '#FFF1F2', accent: '#7DD3FC' },
    techwear: { main: '#1F2937', trim: '#22D3EE', accent: '#10B981' },
    sailor: { main: '#F8FAFC', trim: '#2563EB', accent: '#F43F5E' },
    hanfu: { main: '#0F766E', trim: '#FDE68A', accent: '#99F6E4' },
    mage: { main: '#4C1D95', trim: '#F3D08B', accent: '#C4B5FD' },
  }
  return map[outfit.value] || map.captain
})

const auraColor = computed(() => {
  if (props.guardLevel === 1) return '#F59E0B'
  if (props.guardLevel === 2) return '#A78BFA'
  if (props.guardLevel === 3) return '#38BDF8'
  return 'rgba(255,255,255,0.22)'
})
</script>

<template>
  <div
    class="fleet-doll-wrap"
    :class="[`act-${action || 'idle'}`, { 'is-speaking': speaking }]"
    :style="{ width: `${size}px`, height: `${Math.round(size * 1.15)}px` }"
  >
    <svg
      viewBox="0 0 120 138"
      width="100%"
      height="100%"
      :style="{ transform: facing === 'left' ? 'scaleX(-1)' : 'none', overflow: 'visible' }"
    >
      <!-- Layer 1: Guard Aura Pedestal -->
      <ellipse cx="60" cy="126" rx="34" ry="8" :fill="auraColor" opacity="0.22" />
      <ellipse
        v-if="guardLevel"
        cx="60"
        cy="126"
        rx="28"
        ry="6"
        fill="none"
        :stroke="auraColor"
        stroke-width="2"
        stroke-dasharray="6 4"
      />

      <!-- Layer 2: Back Hair -->
      <g :fill="hairColor" stroke="#18181B" stroke-width="2.2" stroke-linejoin="round">
        <path v-if="hair === 'long'" d="M32 42 C24 68 25 94 31 104 L89 104 C95 94 96 68 88 42 Z" />
        <g v-else-if="hair === 'twintail'">
          <path d="M32 46 C14 54 12 86 22 100 C28 92 32 76 34 56 Z" />
          <path d="M88 46 C106 54 108 86 98 100 C92 92 88 76 86 56 Z" />
        </g>
        <path v-else-if="hair === 'curly'" d="M28 46 C18 62 22 86 32 94 C38 84 82 84 88 94 C98 86 102 62 92 46 Z" />
        <path v-else-if="hair === 'wolf'" d="M30 46 L20 82 L36 88 L84 88 L100 82 L90 46 Z" />
        <g v-else-if="hair === 'bun'">
          <circle cx="32" cy="30" r="11" />
          <circle cx="88" cy="30" r="11" />
        </g>
        <path v-else-if="hair === 'sidetail'" d="M86 44 C104 52 106 86 94 102 C86 92 84 74 84 56 Z" />
      </g>

      <!-- Layer 3: Outfit Body & Legs -->
      <g stroke="#18181B" stroke-width="2.2" stroke-linejoin="round">
        <!-- Legs -->
        <rect x="46" y="106" width="10" height="16" rx="4" fill="#FFE6D5" />
        <rect x="64" y="106" width="10" height="16" rx="4" fill="#FFE6D5" />
        <rect x="44" y="116" width="13" height="7" rx="3" :fill="outfitColors.main" />
        <rect x="63" y="116" width="13" height="7" rx="3" :fill="outfitColors.main" />

        <!-- Torso -->
        <path d="M40 76 L80 76 L84 108 L36 108 Z" :fill="outfitColors.main" />
        <!-- Collar / Trim -->
        <path d="M45 76 L60 88 L75 76" fill="none" :stroke="outfitColors.trim" stroke-width="3" />
        <circle cx="60" cy="92" r="3" :fill="outfitColors.accent" stroke="none" />
      </g>

      <!-- Layer 4: Arms & Held Prop -->
      <g class="doll-arms" stroke="#18181B" stroke-width="2.2" stroke-linecap="round">
        <!-- Left Arm -->
        <path d="M40 80 Q28 90 32 100" fill="none" stroke="#FFE6D5" stroke-width="7" />
        <path d="M40 80 Q28 90 32 100" fill="none" :stroke="outfitColors.main" stroke-width="5" />
        <!-- Right Arm -->
        <path d="M80 80 Q94 86 96 74" fill="none" stroke="#FFE6D5" stroke-width="7" />
        <path d="M80 80 Q94 86 96 74" fill="none" :stroke="outfitColors.main" stroke-width="5" />

        <!-- Held Prop in Right Hand -->
        <g v-if="propItem === 'lightstick'" transform="translate(96, 62)">
          <rect x="-2.5" y="0" width="5" height="14" rx="2" fill="#E2E8F0" />
          <rect x="-3.5" y="-14" width="7" height="15" rx="3.5" fill="#38BDF8" />
        </g>
        <g v-else-if="propItem === 'milktea'" transform="translate(96, 68)">
          <path d="M-6 -6 L6 -6 L4 8 L-4 8 Z" fill="#FDE68A" />
          <line x1="1" y1="-6" x2="3" y2="-13" stroke="#F472B6" stroke-width="2.5" />
        </g>
        <g v-else-if="propItem === 'mic'" transform="translate(96, 64)">
          <rect x="-2" y="0" width="4" height="12" rx="2" fill="#334155" />
          <circle cx="0" cy="-3" r="5" fill="#94A3B8" />
        </g>
        <g v-else-if="propItem === 'wand'" transform="translate(96, 62)">
          <line x1="0" y1="12" x2="0" y2="-6" stroke="#F3D08B" stroke-width="3" />
          <polygon points="0,-13 3,-7 9,-7 4,-3 6,3 0,-1 -6,3 -4,-3 -9,-7 -3,-7" fill="#FDE68A" />
        </g>
        <g v-else-if="propItem === 'coffee'" transform="translate(96, 68)">
          <rect x="-5" y="-5" width="10" height="11" rx="2" fill="#FFFFFF" />
          <rect x="-5" y="-2" width="10" height="4" fill="#92400E" stroke="none" />
        </g>
        <g v-else-if="propItem === 'gamepad'" transform="translate(95, 70)">
          <rect x="-8" y="-4" width="16" height="9" rx="4" fill="#334155" />
          <circle cx="4" cy="0" r="1.5" fill="#38BDF8" stroke="none" />
        </g>
        <g v-else-if="propItem === 'cat_plush'" transform="translate(95, 68)">
          <circle cx="0" cy="0" r="7" fill="#FFF7ED" />
          <polygon points="-6,-4 -3,-10 0,-5" fill="#FFF7ED" />
          <polygon points="6,-4 3,-10 0,-5" fill="#FFF7ED" />
        </g>
        <g v-else-if="propItem === 'sign'" transform="translate(96, 60)">
          <rect x="-9" y="-10" width="18" height="13" rx="3" fill="#F472B6" />
          <line x1="0" y1="3" x2="0" y2="14" stroke="#E2E8F0" stroke-width="2.5" />
        </g>
      </g>

      <!-- Layer 5: Chibi Head & Expressive Face -->
      <g>
        <rect x="30" y="22" width="60" height="54" rx="26" fill="#FFE6D5" stroke="#18181B" stroke-width="2.4" />
        <!-- Blush -->
        <ellipse cx="41" cy="57" rx="5.5" ry="2.8" fill="#FDA4AF" opacity="0.72" />
        <ellipse cx="79" cy="57" rx="5.5" ry="2.8" fill="#FDA4AF" opacity="0.72" />

        <!-- Eyes -->
        <g v-if="expr === 'cool'">
          <rect x="36" y="42" width="19" height="11" rx="3" fill="#111827" stroke="#F3D08B" stroke-width="1.5" />
          <rect x="65" y="42" width="19" height="11" rx="3" fill="#111827" stroke="#F3D08B" stroke-width="1.5" />
          <line x1="55" y1="47" x2="65" y2="47" stroke="#F3D08B" stroke-width="2" />
        </g>
        <g v-else-if="expr === 'happy'">
          <path d="M39 49 Q45 43 51 49" fill="none" stroke="#18181B" stroke-width="2.6" stroke-linecap="round" />
          <path d="M69 49 Q75 43 81 49" fill="none" stroke="#18181B" stroke-width="2.6" stroke-linecap="round" />
        </g>
        <g v-else-if="expr === 'sleepy'">
          <line x1="39" y1="49" x2="51" y2="49" stroke="#18181B" stroke-width="2.6" stroke-linecap="round" />
          <line x1="69" y1="49" x2="81" y2="49" stroke="#18181B" stroke-width="2.6" stroke-linecap="round" />
        </g>
        <g v-else class="doll-eyes">
          <ellipse cx="45" cy="48" rx="5" ry="6" fill="#1E293B" />
          <ellipse cx="75" cy="48" rx="5" ry="6" fill="#1E293B" />
          <circle cx="43.5" cy="46" r="2" fill="#FFFFFF" />
          <circle cx="73.5" cy="46" r="2" fill="#FFFFFF" />
          <polygon v-if="expr === 'star'" points="45,44 46.5,47.5 50,48 46.5,49.5 45,53 43.5,49.5 40,48 43.5,47.5" fill="#FDE68A" />
          <polygon v-if="expr === 'star'" points="75,44 76.5,47.5 80,48 76.5,49.5 75,53 73.5,49.5 70,48 73.5,47.5" fill="#FDE68A" />
        </g>

        <!-- Mouth -->
        <ellipse v-if="speaking" cx="60" cy="62" rx="4.5" ry="4" fill="#FB7185" stroke="#18181B" stroke-width="1.6" />
        <circle v-else-if="expr === 'wow'" cx="60" cy="62" r="3.5" fill="#FB7185" stroke="#18181B" stroke-width="1.6" />
        <path v-else-if="expr === 'smug'" d="M54 62 Q61 65 66 59" fill="none" stroke="#18181B" stroke-width="2.2" stroke-linecap="round" />
        <path v-else d="M55 61 Q60 66 65 61" fill="none" stroke="#18181B" stroke-width="2.2" stroke-linecap="round" />
      </g>

      <!-- Layer 6: Front Hair & Bangs -->
      <g :fill="hairColor" stroke="#18181B" stroke-width="2.2" stroke-linejoin="round">
        <path d="M29 44 C29 22 44 16 60 16 C76 16 91 22 91 44 C82 34 73 38 66 32 C60 39 52 34 44 39 C38 35 33 38 29 44 Z" />
        <path v-if="hair === 'ahoge'" d="M60 16 Q66 4 74 10 Q66 13 62 17 Z" />
      </g>

      <!-- Layer 7: Headwear -->
      <g stroke="#18181B" stroke-width="2.2" stroke-linejoin="round">
        <g v-if="hat === 'cat_ears'">
          <polygon points="33,26 27,8 45,18" :fill="hairColor" />
          <polygon points="87,26 93,8 75,18" :fill="hairColor" />
        </g>
        <g v-else-if="hat === 'bunny_ears'">
          <ellipse cx="42" cy="10" rx="6" ry="14" transform="rotate(-12 42 10)" fill="#FFF1F2" />
          <ellipse cx="78" cy="10" rx="6" ry="14" transform="rotate(12 78 10)" fill="#FFF1F2" />
        </g>
        <g v-else-if="hat === 'mecha_bunny'">
          <path d="M35 20 L30 2 L43 14 Z" fill="#38BDF8" />
          <path d="M85 20 L90 2 L77 14 Z" fill="#38BDF8" />
        </g>
        <polygon v-else-if="hat === 'crown'" points="44,18 46,6 54,13 60,4 66,13 74,6 76,18" fill="#FBBF24" />
        <g v-else-if="hat === 'captain_hat'">
          <path d="M35 20 L42 6 L78 6 L85 20 Z" fill="#1E3A5F" />
          <rect x="33" y="17" width="54" height="5" rx="2" fill="#F3D08B" />
        </g>
        <ellipse v-else-if="hat === 'halo'" cx="60" cy="8" rx="18" ry="4.5" fill="none" stroke="#FDE68A" stroke-width="3.2" />
        <g v-else-if="hat === 'headphones'">
          <path d="M27 46 C27 16 93 16 93 46" fill="none" stroke="#334155" stroke-width="4" />
          <rect x="23" y="40" width="8" height="16" rx="4" fill="#38BDF8" />
          <rect x="89" y="40" width="8" height="16" rx="4" fill="#38BDF8" />
        </g>
        <g v-else-if="hat === 'ribbon'">
          <polygon points="60,16 46,9 46,23" fill="#F472B6" />
          <polygon points="60,16 74,9 74,23" fill="#F472B6" />
          <circle cx="60" cy="16" r="4" fill="#FDE68A" />
        </g>
        <g v-else-if="hat === 'devil_horns'">
          <path d="M38 20 Q32 8 39 6 Q43 13 44 18 Z" fill="#EF4444" />
          <path d="M82 20 Q88 8 81 6 Q77 13 76 18 Z" fill="#EF4444" />
        </g>
      </g>
    </svg>
  </div>
</template>

<style scoped>
.fleet-doll-wrap {
  display: inline-flex;
  align-items: flex-end;
  justify-content: center;
  transform-origin: bottom center;
  animation: doll-breathe 2.6s ease-in-out infinite;
}
.act-walk { animation: doll-walk 0.45s ease-in-out infinite; }
.act-dance { animation: doll-dance 0.6s ease-in-out infinite; }
.act-cheer { animation: doll-cheer 0.42s ease-in-out infinite; }
.act-spin { animation: doll-spin 0.85s ease-in-out infinite; }
.act-wave .doll-arms { animation: doll-wave-arm 0.5s ease-in-out infinite; transform-origin: 80px 80px; }
.act-heart { animation: doll-cheer 0.7s ease-in-out infinite; }
.act-sleep { opacity: 0.82; animation: doll-breathe 4s ease-in-out infinite; }

@keyframes doll-breathe {
  0%, 100% { transform: translateY(0) scaleY(1); }
  50% { transform: translateY(-2px) scaleY(1.015); }
}
@keyframes doll-walk {
  0%, 100% { transform: translateY(0) rotate(-2deg); }
  50% { transform: translateY(-6px) rotate(2deg); }
}
@keyframes doll-dance {
  0%, 100% { transform: translateY(0) rotate(-5deg); }
  50% { transform: translateY(-8px) rotate(5deg); }
}
@keyframes doll-cheer {
  0%, 100% { transform: translateY(0) scale(1); }
  50% { transform: translateY(-10px) scale(1.04); }
}
@keyframes doll-spin {
  0% { transform: rotateY(0deg); }
  100% { transform: rotateY(360deg); }
}
@keyframes doll-wave-arm {
  0%, 100% { transform: rotate(0deg); }
  50% { transform: rotate(-14deg); }
}
</style>
