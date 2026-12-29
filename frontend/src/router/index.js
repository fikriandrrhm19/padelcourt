import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/public/HomeView.vue'
import VenueListView from '../views/public/VenueListView.vue'
import VenueDetailView from '../views/public/VenueDetailView.vue'
import CourtBookingView from '../views/public/CourtBookingView.vue'
import LoginView from '../views/public/LoginView.vue'
import RegisterView from '../views/public/RegisterView.vue'
import NotFoundView from '../views/public/NotFoundView.vue'
import MyBookingsView from '../views/customer/MyBookingsView.vue'
import BookingDetailView from '../views/customer/BookingDetailView.vue'
import ProfileView from '../views/customer/ProfileView.vue'
import DashboardView from '../views/manager/DashboardView.vue'
import ManagerBookingsView from '../views/manager/ManagerBookingsView.vue'
import ManagerCourtsView from '../views/manager/ManagerCourtsView.vue'
import ManagerVenueView from '../views/manager/ManagerVenueView.vue'

/**
 * Application routes (Phase 1 UI complete — mock preview only).
 *
 * NOTE: Route meta fields (`layout`, `requiresAuth`, `roles`) are for UX only.
 * Real authentication, RBAC, and ownership checks are enforced in FastAPI.
 */
const routes = [
  { path: '/', name: 'home', component: HomeView, meta: { layout: 'public' } },
  { path: '/venues', name: 'venues', component: VenueListView, meta: { layout: 'public' } },
  { path: '/venues/:venueId', name: 'venue-detail', component: VenueDetailView, meta: { layout: 'public' } },
  { path: '/courts/:courtId/book', name: 'court-booking', component: CourtBookingView, meta: { layout: 'public' } },
  { path: '/login', name: 'login', component: LoginView, meta: { layout: 'public' } },
  { path: '/register', name: 'register', component: RegisterView, meta: { layout: 'public' } },
  {
    path: '/bookings',
    name: 'my-bookings',
    component: MyBookingsView,
    meta: { layout: 'public', requiresAuth: true, roles: ['customer'] },
  },
  {
    path: '/bookings/:bookingId',
    name: 'booking-detail',
    component: BookingDetailView,
    meta: { layout: 'public', requiresAuth: true, roles: ['customer', 'venue_manager'] },
  },
  {
    path: '/profile',
    name: 'profile',
    component: ProfileView,
    meta: { layout: 'public', requiresAuth: true },
  },
  {
    path: '/manager',
    name: 'manager-dashboard',
    component: DashboardView,
    meta: { layout: 'manager', requiresAuth: true, roles: ['venue_manager'] },
  },
  {
    path: '/manager/bookings',
    name: 'manager-bookings',
    component: ManagerBookingsView,
    meta: { layout: 'manager', requiresAuth: true, roles: ['venue_manager'] },
  },
  {
    path: '/manager/courts',
    name: 'manager-courts',
    component: ManagerCourtsView,
    meta: { layout: 'manager', requiresAuth: true, roles: ['venue_manager'] },
  },
  {
    path: '/manager/venue',
    name: 'manager-venue',
    component: ManagerVenueView,
    meta: { layout: 'manager', requiresAuth: true, roles: ['venue_manager'] },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: NotFoundView,
    meta: { layout: 'public' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

export default router
