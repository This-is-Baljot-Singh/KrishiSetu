# KrishiSetu Frontend - React + Vite + TypeScript

Modern, type-safe cold chain dashboard for farmers and fleet managers built with React, Vite, and TypeScript.

## 🚀 Quick Start

### Prerequisites
- Node.js 18+ 
- npm or yarn

### Installation

```bash
cd krishisetu_ui
npm install
```

### Development

```bash
npm run dev
```

Opens http://localhost:5173 in your browser.

### Build for Production

```bash
npm run build
npm run preview
```

## 🏗️ Project Structure

```
src/
├── components/           # React components
│   ├── Dashboard.tsx     # Main dashboard layout
│   ├── AgentStatus.tsx   # Real-time agent orchestration display
│   ├── ActiveShipments.tsx
│   ├── Alerts.tsx
│   ├── HITLApproval.tsx  # Human-in-the-loop approval widget
│   └── *.module.css      # Component styles
├── services/
│   └── api.ts            # Axios API client with retry logic
├── types/
│   └── index.ts          # TypeScript type definitions
├── utils/
│   └── format.ts         # Formatting utilities (dates, currency, etc)
├── styles/
│   └── global.css        # Global styles and CSS variables
├── App.tsx               # Root component
└── main.tsx              # React entry point
```

## 🔑 Key Features

### Real-Time Agent Orchestration
- Live display of 4 agents (MasterOrchestrator, Logistics, Quality, Economic)
- Status tracking: IDLE, THINKING, PROCESSING, WAITING_FOR_APPROVAL
- Progress indicators with 3-second auto-refresh
- Animated loading states

### Active Shipments
- Live list of in-motion deliveries
- Status badges with color coding
- Quality score progress bars
- Cost increase alerts
- 10-second auto-refresh

### System Alerts
- Critical, Warning, and Info severity levels
- Real-time system notifications
- Alert detail modals with metadata
- 15-second polling

### HITL Approval Widget
- Cost comparison (Rupees: old → new)
- Route optimization details
- Accept/Reject buttons with loading states
- Approval expiration countdown
- Success/error feedback

### Responsive Design
- Mobile-first CSS Grid/Flexbox
- Collapsible sections for better UX
- Touch-friendly buttons and controls
- Dark mode ready (CSS variables)

## 🔌 API Integration

### Base URL Configuration

Create `.env` file:
```env
VITE_API_BASE_URL=http://localhost:8000
```

### Connected Endpoints

- `GET /api/v1/agents/status` - Agent orchestration status
- `GET /api/v1/approval/pending` - Pending HITL approvals
- `POST /api/v1/approval/approve/{id}` - Accept approval
- `POST /api/v1/approval/reject/{id}` - Reject approval
- `POST /api/v1/agents/orchestrate/delivery` - Trigger workflow

### Error Handling

- Network timeout: 30 seconds
- Automatic retry: 3 attempts for transient errors
- Request/response logging in development
- User-friendly error messages in UI

## 📦 Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| react | ^18.2.0 | UI library |
| react-dom | ^18.2.0 | DOM rendering |
| vite | ^5.0.0 | Build tool |
| typescript | ^5.2.0 | Type safety |
| axios | ^1.6.5 | HTTP client |
| date-fns | ^2.30.1 | Date formatting |

## 🎨 Theming

Global CSS variables in `src/styles/global.css`:

```css
--primary: #2E7D32         /* Cropland green */
--success: #4CAF50
--warning: #FF9800
--error: #F44336
--info: #2196F3
```

## 🧪 Development Tips

### Debugging API Calls
Check browser DevTools Console for request/response logs:
```
[API] GET /api/v1/agents/status
[API] Response: 200
```

### Component Hot Reload
Vite enables fast refresh - edit components and see changes instantly.

### Type Checking
```bash
npm run type-check
```

## 📱 Browser Support

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- Mobile browsers (iOS Safari, Chrome Mobile)

## 🚀 Performance Optimizations

- CSS Modules for scoped styling
- Dynamic imports for code splitting
- Request debouncing/throttling for API calls
- Memoization for expensive computations
- Efficient re-rendering with React hooks

## 🔐 Security

- CORS proxy configured for API integration
- XSS protection through React's escaping
- Type safety prevents runtime errors
- Content Security Policy ready

## 📝 Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| VITE_API_BASE_URL | http://localhost:8000 | Backend API base URL |

## 🐛 Troubleshooting

**Port 5173 already in use:**
```bash
npm run dev -- --port 3000
```

**API connection refused:**
- Verify FastAPI backend is running on http://localhost:8000
- Check VITE_API_BASE_URL in .env
- Review browser console for CORS errors

**Build fails:**
```bash
rm -rf node_modules package-lock.json
npm install
npm run build
```

## 📚 Additional Resources

- [React Documentation](https://react.dev)
- [Vite Guide](https://vitejs.dev)
- [TypeScript Handbook](https://www.typescriptlang.org/docs)
- [Axios Documentation](https://axios-http.com)

## 📄 License

MIT - See LICENSE file for details
