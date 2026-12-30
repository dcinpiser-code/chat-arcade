import { createRouter, createWebHistory } from 'vue-router'
import ControlLayout from './views/ControlLayout.vue'
import DashboardView from './views/DashboardView.vue'
import FleetView from './views/FleetView.vue'
import StudioFxHubView from './views/StudioFxHubView.vue'
import RadioHubView from './views/RadioHubView.vue'
import InteractHubView from './views/InteractHubView.vue'
import ArcadeHubView from './views/ArcadeHubView.vue'
import SystemHubView from './views/SystemHubView.vue'
import OverlayView from './views/OverlayView.vue'
import DockView from './views/DockView.vue'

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
        { path: 'fleet', name: 'fleet', component: FleetView },
        { path: 'studio-fx', name: 'studio-fx', component: StudioFxHubView },
        { path: 'radio', name: 'radio', component: RadioHubView },
        { path: 'interact', name: 'interact', component: InteractHubView },
        { path: 'arcade', name: 'arcade', component: ArcadeHubView },
        { path: 'system', name: 'system', component: SystemHubView },
        // Legacy route redirects
        { path: 'gifts', redirect: '/studio-fx?tab=gifts' },
        { path: 'widgets', redirect: '/studio-fx?tab=widgets' },
        { path: 'songs', redirect: '/radio?tab=songs' },
        { path: 'marshmallow', redirect: '/radio?tab=marshmallow' },
        { path: 'scratch', redirect: '/interact?tab=scratch' },
        { path: 'review', redirect: '/interact?tab=review' },
        { path: 'raffle', redirect: '/interact?tab=raffle' },
        { path: 'poll', redirect: '/interact?tab=poll' },
        { path: 'draw', redirect: '/interact?tab=draw' },
        { path: 'queue', redirect: '/interact?tab=queue' },
        { path: 'games', redirect: '/arcade?tab=games' },
        { path: 'celebration', redirect: '/arcade?tab=celebration' },
        { path: 'impression', redirect: '/system?tab=impression' },
        { path: 'checkin', redirect: '/system?tab=checkin' },
        { path: 'integrations', redirect: '/system?tab=integrations' },
        { path: 'history', redirect: '/system?tab=history' },
        { path: 'settings', redirect: '/system?tab=settings' },
        { path: 'guide', redirect: '/system?tab=guide' },
      ],
    },
  ],
})
