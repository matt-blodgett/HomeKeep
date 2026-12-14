import { createRouter, createWebHistory } from 'vue-router'

import LandingLayout from './layouts/LandingLayout.vue'
import MainLayout from './layouts/MainLayout.vue'

import HomeView from './views/HomeView.vue'
import LandingView from './views/LandingView.vue'
import Error404View from './views/Error404View.vue'
import AccountView from './views/AccountView.vue'

const authView = () => import('./views/AuthView.vue')

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  sensitive: true,
  routes: [
    {
      path: '/',
      component: LandingLayout,
      children: [
        { path: '', name: 'landing', component: LandingView },
        { path: 'login', name: 'login', component: authView, props: { page: 'login' } },
        { path: 'logout', name: 'logout', component: authView, props: { page: 'logout' } },
        { path: 'signup', name: 'signup', component: authView, props: { page: 'signup' } },
      ]
    },
    {
      path: '/app',
      component: MainLayout,
      children: [
        { path: '', redirect: { name: 'home' } },
        { path: 'home', name: 'home', component: HomeView },
        { path: 'account', name: 'account', component: AccountView },
      ]
    },
    {
      path: '/:_(.*)*',
      component: MainLayout,
      children: [
        {
          path: '',
          component: Error404View
        }
      ]
    }
  ],
})
