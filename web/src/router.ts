import { createRouter, createWebHistory } from 'vue-router'
import ControlLayout from './views/ControlLayout.vue'
import DashboardView from './views/DashboardView.vue'
import RaffleView from './views/RaffleView.vue'
import DrawView from './views/DrawView.vue'
import PollView from './views/PollView.vue'
import QueueView from './views/QueueView.vue'
import SongsView from './views/SongsView.vue'
import ImpressionView from './views/ImpressionView.vue'
import CheckinView from './views/CheckinView.vue'
import GiftsView from './views/GiftsView.vue'
import GamesView from './views/GamesView.vue'
import ScratchView from './views/ScratchView.vue'
import ReviewView from './views/ReviewView.vue'
import HistoryView from './views/HistoryView.vue'
import SettingsView from './views/SettingsView.vue'
import MarshmallowView from './views/MarshmallowView.vue'
import CelebrationView from './views/CelebrationView.vue'
import WidgetsView from './views/WidgetsView.vue'
import IntegrationsView from './views/IntegrationsView.vue'
import OverlayView from './views/OverlayView.vue'
import DockView from './views/DockView.vue'
import GuideView from './views/GuideView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/dock', name: 'dock', component: DockView },
    { path: '/overlay', component: OverlayView, props: { mode: 'auto' } },
    { path: '/overlay/:mode', component: OverlayView, props: true },
    { path: '/overlay/game/:gameId', component: OverlayView, props: (r) => ({ mode: 'game', gameId: String(r.params.gameId) }) },
    {
      path: '/',
      component: ControlLayout,
      children: [
        { path: '', name: 'dashboard', component: DashboardView },
        { path: 'raffle', name: 'raffle', component: RaffleView },
        { path: 'draw', name: 'draw', component: DrawView },
        { path: 'scratch', name: 'scratch', component: ScratchView },
        { path: 'review', name: 'review', component: ReviewView },
        { path: 'poll', name: 'poll', component: PollView },
        { path: 'songs', name: 'songs', component: SongsView },
        { path: 'queue', name: 'queue', component: QueueView },
        { path: 'impression', name: 'impression', component: ImpressionView },
        { path: 'checkin', name: 'checkin', component: CheckinView },
        { path: 'marshmallow', name: 'marshmallow', component: MarshmallowView },
        { path: 'celebration', name: 'celebration', component: CelebrationView },
        { path: 'widgets', name: 'widgets', component: WidgetsView },
        { path: 'gifts', name: 'gifts', component: GiftsView },
        { path: 'games', name: 'games', component: GamesView },
        { path: 'integrations', name: 'integrations', component: IntegrationsView },
        { path: 'history', name: 'history', component: HistoryView },
        { path: 'settings', name: 'settings', component: SettingsView },
        { path: 'guide', name: 'guide', component: GuideView },
      ],
    },
  ],
})
