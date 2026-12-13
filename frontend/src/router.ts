import { createRouter, createWebHistory } from 'vue-router'

import HomeView from './views/HomeView.vue'
import LandingView from './views/LandingView.vue'

import Error404 from './views/Error404.vue'

const accountView = () => import('./views/AccountView.vue')

import LandingLayout from './layouts/LandingLayout.vue'
import MainLayout from './layouts/MainLayout.vue'

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  sensitive: true,
  routes: [
    {
      path: '/',
      component: LandingLayout,
      children: [
        { path: '', name: 'landing', component: LandingView },
        { path: 'login', name: 'login', component: accountView, props: { page: 'login' } },
        { path: 'signup', name: 'signup', component: accountView, props: { page: 'signup' } },
      ]
    },
    {
      path: '/app',
      component: MainLayout,
      children: [
        { path: 'home', name: 'home', component: HomeView },
      ]
    },
    {
      path: '/:_(.*)*',
      component: MainLayout,
      children: [
        {
          path: '',
          component: Error404
        }
      ]
    }
  ],
})
