# CloudAdvisor AI - Web Interface

Beautiful, modern landing page and chat demo for CloudAdvisor AI.

## Files

- **`index.html`** - Main landing page with features, pricing, and information
- **`demo.html`** - Interactive chat interface to try the CloudAdvisor AI
- **`styles.css`** - Complete styling with Emergent.sh-inspired dark theme
- **`script.js`** - Landing page animations and interactions
- **`chat.js`** - Chat interface logic and API integration

## Design Features

### 🎨 Visual Design
- Dark gradient theme (purple/blue aesthetic)
- Smooth animations and transitions
- Glassmorphism effects
- Responsive design for all devices
- Floating gradient orbs in background

### ⚡ Animations
- Fade-in on scroll for sections
- Smooth hover effects on cards
- Typing indicator in chat
- Message slide-in animations
- Staggered feature card animations

### 💬 Chat Interface
- Real-time connection to `/cloud-advisor` API
- Session management with unique thread IDs
- Message formatting with markdown support
- Quick example suggestions
- Reset conversation feature
- Typing indicator
- Smooth scrolling

## Usage

### Development
```bash
# Server automatically serves these files
python main.py

# Visit:
# http://localhost:8000           -> Landing page
# http://localhost:8000/demo      -> Chat demo
# http://localhost:8000/docs      -> API docs
```

### Customization

#### Change Colors
Edit `styles.css` `:root` variables:
```css
:root {
    --accent-primary: #6366f1;      /* Main purple */
    --accent-secondary: #8b5cf6;    /* Secondary purple */
    /* ... */
}
```

#### Update Content
- **Landing page**: Edit `index.html`
- **Features**: Modify `.feature-card` sections
- **Pricing**: Update `.pricing-card` content
- **Brand name**: Change "CloudAdvisor AI" throughout

#### API Connection
Edit `chat.js`:
```javascript
const API_BASE_URL = 'http://localhost:8000';  // Change this
```

## Browser Support

- ✅ Chrome 90+
- ✅ Firefox 88+
- ✅ Safari 14+
- ✅ Edge 90+

## Performance

- Minimal JavaScript (< 5KB)
- CSS animations (GPU accelerated)
- Lazy loading for images
- Optimized for 60fps
- No external dependencies (except Google Fonts)

## Inspiration

Design inspired by:
- [Emergent.sh](https://app.emergent.sh) - Dark theme and gradients
- Modern SaaS landing pages
- Glassmorphism design trend
- Linear.app - Clean animations

## Future Enhancements

- [ ] Add architecture diagram visualization
- [ ] Implement pricing calculator
- [ ] Add user authentication
- [ ] Conversation history export
- [ ] Dark/light theme toggle
- [ ] More animation effects
- [ ] Blog section
- [ ] Customer testimonials

