---
description: Create a new mimos-toolkit app template with full CLI integration and testing
model: opus
---

# Create Mimos Toolkit Template

You are tasked with creating a new app template for the mimos-toolkit CLI. This template will allow users to scaffold complete ChatGPT Apps with a single command.

## CRITICAL: Template Requirements

Every template MUST:
1. Follow the exact file structure defined below
2. Use ONLY the supported placeholders
3. Include both server (MCP) and widget (React) components
4. Work with the existing `create.js` CLI infrastructure
5. Be testable via `npm run build` and `npm start`

## CRITICAL: Templates Are Generic Boilerplate

**Templates are NOT custom designs.** They are minimal, reusable scaffolding that users will customize.

### DO:
- Create generic, placeholder content (e.g., "Item 1", "Item 2", "Sample Title")
- Use simple, standard UI patterns (lists, cards, forms)
- Include minimal mock data with obvious placeholder values
- Keep component logic simple and extensible
- Use generic naming (e.g., `items`, `data`, `content`)

### DO NOT:
- Design custom UI layouts or visual styles beyond basic dark theme
- Create elaborate business logic or workflows
- Add domain-specific features or terminology
- Spend time on aesthetic decisions
- Create complex animations or interactions
- Add features beyond the core template pattern

### Template Philosophy:
A template answers: "What is the minimal structure needed to demonstrate this pattern?"

**Good template content:**
```javascript
const MOCK_ITEMS = [
  { id: '1', title: 'Item One', description: 'Description for item one' },
  { id: '2', title: 'Item Two', description: 'Description for item two' },
];
```

**Bad template content (too specific):**
```javascript
const MOCK_RECIPES = [
  { id: 'pasta-carbonara', title: 'Classic Pasta Carbonara', cuisine: 'Italian', prepTime: 25, ingredients: [...] },
  // ... elaborate domain-specific data
];
```

The user will replace all mock data and customize the UI. Your job is to provide the working skeleton.

## Initial Response

When this command is invoked:

1. **If a template name/description was provided**:
   - Immediately begin the design process
   - Skip the default message

2. **If no parameters provided**, respond with:
```
I'll help you create a new mimos-toolkit template. Please provide:

1. Template name (kebab-case, e.g., `recipe-cookbook`)
2. Brief description of what the template does
3. Key features/components it should include
4. Use cases it addresses

Example: "Create a survey-quiz template for multi-step questionnaires with branching logic"
```

Then wait for the user's input.

## Supported Placeholders

Templates use these placeholders that are automatically replaced during scaffolding:

| Placeholder | Description | Example Value |
|-------------|-------------|---------------|
| `{{APP_NAME}}` | App name in kebab-case | `my-shop` |
| `{{APP_NAME_PASCAL}}` | App name in PascalCase | `MyShop` |
| `{{COMPANY_NAME}}` | Company display name | `My Store` |
| `{{SERVER_NAME}}` | Server package name | `my-shop-server` |
| `{{TOOL_NAME}}` | Primary MCP tool name | `browse_my_shop_products` |
| `{{SUBMIT_TOOL_NAME}}` | Secondary MCP tool name | `submit_my_shop_order` |

**IMPORTANT**: These are the ONLY placeholders available. Do NOT invent new ones.

## Required Template Structure

Every template MUST have this exact structure:

```
mimos-toolkit/templates/<template-name>/
├── .gitignore.tpl
├── README.md.tpl
├── test-with-ngrok.sh.tpl
├── {{APP_NAME}}-server/
│   ├── package.json.tpl
│   └── server.js.tpl
└── {{APP_NAME}}-widget-ui/
    ├── index.html.tpl
    ├── package.json.tpl
    ├── src/
    │   ├── <TemplateType>App.tsx.tpl      # Main app component
    │   ├── components/
    │   │   └── <Component>.tsx.tpl        # UI components
    │   ├── index.css.tpl
    │   ├── main.tsx.tpl
    │   └── types/
    │       ├── <type>.ts.tpl              # Template-specific types
    │       └── openai.d.ts.tpl
    ├── tsconfig.app.json.tpl
    ├── tsconfig.json.tpl
    ├── tsconfig.node.json.tpl
    └── vite.config.ts.tpl
```

## Step-by-Step Implementation Process

### Step 1: Identify the Template Pattern

Before writing any code, identify the **structural pattern** (not a custom design):

1. **Identify the core pattern type**:
   - List → Detail (browse items, view one)
   - Multi-step form (wizard with steps)
   - Single view (one interactive component)
   - List → Detail → Action (browse, view, submit)

2. **Define minimal data structure**:
   - Use generic field names: `id`, `title`, `description`, `items`
   - Keep interfaces simple with 3-5 fields max
   - Avoid domain-specific terminology

3. **Define the two MCP tools**:
   - Primary tool: What data does it return? (e.g., list of items)
   - Secondary tool: What action does it handle? (e.g., selection, submission)
   - Keep arguments minimal (1-3 optional filters)

4. **Confirm pattern with user** before proceeding:
   ```
   I'll create a [pattern-type] template with:
   - Primary tool: {{TOOL_NAME}} (returns list of generic items)
   - Secondary tool: {{SUBMIT_TOOL_NAME}} (handles item selection)
   - Views: [List view] → [Detail view]
   
   This is standard boilerplate - you'll customize the data and UI after scaffolding.
   Proceed?
   ```

### Step 2: Create the Template Files

Create ALL files in this exact order:

#### 2.1: Server Files (`{{APP_NAME}}-server/`)

**package.json.tpl**:
```json
{
  "name": "{{APP_NAME}}-server",
  "version": "1.0.0",
  "description": "MCP server for {{COMPANY_NAME}} <template-type>",
  "type": "module",
  "main": "server.js",
  "scripts": {
    "start": "node server.js",
    "dev": "node --watch server.js"
  },
  "dependencies": {
    "@modelcontextprotocol/sdk": "^1.0.0",
    "express": "^4.21.0",
    "zod": "^3.23.8"
  }
}
```

**server.js.tpl** MUST include:
- Express app setup
- McpServer initialization with `{{SERVER_NAME}}`
- Widget resource registration at `ui://widget/{{APP_NAME}}.html`
- Primary tool registration using `{{TOOL_NAME}}`
- Secondary tool registration using `{{SUBMIT_TOOL_NAME}}`
- Health check endpoint at `/`
- MCP endpoint at `/mcp`
- Mock data for development
- `structuredContent` in tool responses

#### 2.2: Widget UI Files (`{{APP_NAME}}-widget-ui/`)

**index.html.tpl**:
```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <title>{{COMPANY_NAME}} <Template Title></title>
    <style>
      html, body {
        margin: 0;
        padding: 0;
        background: transparent !important;
      }
    </style>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

**main.tsx.tpl**:
```tsx
import React from 'react';
import ReactDOM from 'react-dom/client';
import <TemplateType>App from './<TemplateType>App.tsx';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <<TemplateType>App />
  </React.StrictMode>
);
```

**<TemplateType>App.tsx.tpl** MUST include:
- Poll for `window.openai.toolOutput` (structuredContent)
- Development mode via `?dev=true` URL parameter
- Mock data for development testing
- Loading, error, and empty states
- Integration with `window.openai.sendFollowUpMessage` for interactions
- Log messages prefixed with `[{{APP_NAME}}]`

**package.json.tpl**:
```json
{
  "name": "{{APP_NAME}}-widget-ui",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.2.0",
    "react-dom": "^18.2.0"
  },
  "devDependencies": {
    "@types/react": "^18.2.43",
    "@types/react-dom": "^18.2.17",
    "@vitejs/plugin-react": "^4.2.1",
    "typescript": "^5.2.2",
    "vite": "^5.0.8",
    "vite-plugin-singlefile": "^2.0.0"
  }
}
```

**vite.config.ts.tpl** (ALWAYS use this exact content):
```typescript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { viteSingleFile } from 'vite-plugin-singlefile';

export default defineConfig({
  plugins: [react(), viteSingleFile()],
  build: {
    outDir: 'dist',
    assetsInlineLimit: 100000000,
    chunkSizeWarningLimit: 100000000,
    cssCodeSplit: false,
    rollupOptions: {
      output: {
        inlineDynamicImports: true
      }
    }
  }
});
```

**tsconfig.json.tpl** (ALWAYS use this exact content):
```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,

    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",

    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"]
}
```

**types/openai.d.ts.tpl** (ALWAYS use this exact content):
```typescript
export {};

declare global {
  interface Window {
    openai?: {
      requestDisplayMode?: (options: {
        mode: 'inline' | 'fullscreen';
      }) => Promise<void> | void;
      sendFollowUpMessage?: (options: { prompt: string }) => Promise<void> | void;
      callTool?: (options: {
        name: string;
        arguments: Record<string, unknown>;
      }) => Promise<{ isError?: boolean; content?: unknown } | undefined>;
      toolOutput?: Record<string, unknown>;
      widgetState?: {
        get?: <T = Record<string, unknown>>() => T | undefined;
        set?: <T = Record<string, unknown>>(state: T) => void;
      };
      displayMode?: 'inline' | 'fullscreen';
    };
  }
}
```

#### 2.3: Root Files

**test-with-ngrok.sh.tpl**:
```bash
#!/bin/bash

# {{COMPANY_NAME}} <Template Type> - ngrok Test Script
# Builds the UI, starts the server, and exposes via ngrok

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==================================="
echo "{{COMPANY_NAME}} <Template Type> - Test Setup"
echo "==================================="
echo ""

# Check for ngrok
if ! command -v ngrok &> /dev/null; then
    echo "Error: ngrok is not installed."
    echo "Install it from https://ngrok.com/download"
    exit 1
fi

# Build the UI
echo "Building UI..."
cd "{{APP_NAME}}-widget-ui"
npm install
npm run build
cd ..

# Start the server in the background
echo "Starting MCP server..."
cd "{{APP_NAME}}-server"
npm install
npm start &
SERVER_PID=$!
cd ..

# Wait for server to be ready
echo "Waiting for server to start..."
sleep 3

# Start ngrok
echo ""
echo "Starting ngrok tunnel on port 8000..."
echo "Copy the HTTPS URL and use it in ChatGPT Developer Mode"
echo ""

ngrok http 8000

# Cleanup on exit
trap "kill $SERVER_PID 2>/dev/null" EXIT
```

**.gitignore.tpl**:
```
node_modules/
dist/
.DS_Store
*.log
.env
.env.local
```

**README.md.tpl**: Document the template with:
- Project structure
- Features
- Prerequisites
- Quick start guide
- MCP tools documentation
- Customization instructions
- Environment variables
- Testing prompts

### Step 3: Wire Up the CLI

After creating all template files, you MUST update these files in `mimos-toolkit/src/`:

#### 3.1: Add Export Function in `create.js`

Add a new function following this pattern:

```javascript
/**
 * Create a new app from the <template-name> template
 */
export async function createFrom<TemplatePascal>Template(options) {
  const { name, company, output } = options;

  // Validate name is kebab-case
  if (!/^[a-z][a-z0-9-]*$/.test(name)) {
    console.error('Error: App name must be kebab-case (e.g., <example-name>)');
    process.exit(1);
  }

  const replacements = {
    'APP_NAME': name,
    'APP_NAME_PASCAL': toPascalCase(name),
    'COMPANY_NAME': company,
    'SERVER_NAME': `${name}-server`,
    'TOOL_NAME': `<action>_${toSnakeCase(name)}_<resource>`,
    'SUBMIT_TOOL_NAME': `<submit_action>_${toSnakeCase(name)}_<resource>`,
  };

  const templateDir = path.resolve(__dirname, '../../templates/<template-name>');
  const outputDir = path.resolve(process.cwd(), output, name);

  // Check if output directory already exists
  if (await fs.pathExists(outputDir)) {
    console.error(`Error: Directory already exists: ${outputDir}`);
    process.exit(1);
  }

  console.log(`Creating ${name} from <template-name> template...`);
  console.log(`  Company: ${company}`);
  console.log(`  Output: ${outputDir}`);
  console.log('');

  await fs.ensureDir(outputDir);
  await processTemplateDir(templateDir, outputDir, replacements);

  console.log('✓ Project created successfully!');
  console.log('');
  console.log('Next steps:');
  console.log(`  1. cd ${path.relative(process.cwd(), outputDir)}`);
  console.log(`  2. cd ${name}-widget-ui && npm install && npm run build`);
  console.log(`  3. cd ../${name}-server && npm install && npm start`);
  console.log(`  4. Run ./test-with-ngrok.sh to expose the server`);
  console.log('');
  console.log('See README.md for customization guide.');
}
```

#### 3.2: Update `index.js`

1. Add import for the new function:
```javascript
import { ..., createFrom<TemplatePascal>Template } from './commands/create.js';
```

2. Add the template to the `create-from-template` command's action:
```javascript
} else if (template === '<template-name>') {
  await createFrom<TemplatePascal>Template(options);
}
```

3. Add to the error message listing available templates:
```javascript
console.error('  - <template-name>');
```

### Step 4: Update Documentation

Update `mimos-toolkit/README.md` to add documentation for the new template:

1. Add to the "Available Templates" section
2. Include usage example
3. Document MCP tools
4. Document customization options

### Step 5: Test the Template

**CRITICAL**: You MUST verify the template works by running these commands:

```bash
# 1. Navigate to workspace root
cd /path/to/helios-demo-apps

# 2. Create a test app from the template
node mimos-toolkit/bin/mimos-toolkit.js create-from-template <template-name> \
  --name test-<template-name> \
  --company "Test Company" \
  --output ./client-demos

# 3. Build the widget UI
cd client-demos/test-<template-name>/test-<template-name>-widget-ui
npm install
npm run build

# 4. Verify the build succeeded (check for dist/index.html)
ls -la dist/

# 5. Start the server
cd ../test-<template-name>-server
npm install
npm start

# 6. Test the MCP endpoint (in a new terminal)
curl http://localhost:8000/

# 7. Clean up test app after verification
cd ../..
rm -rf test-<template-name>
```

## Success Criteria

The template is complete when:

1. **CLI Integration**:
   - [ ] `create.js` has the new export function
   - [ ] `index.js` imports and routes to the new function
   - [ ] `README.md` documents the new template

2. **Template Files**:
   - [ ] All files in the required structure exist
   - [ ] All files use `.tpl` extension
   - [ ] Placeholders are correctly used (no custom placeholders)
   - [ ] Directory names use `{{APP_NAME}}-server` and `{{APP_NAME}}-widget-ui`

3. **Build Verification**:
   - [ ] `npm install` succeeds in widget-ui
   - [ ] `npm run build` succeeds in widget-ui (produces `dist/index.html`)
   - [ ] `npm install` succeeds in server
   - [ ] `npm start` starts the server without errors

4. **Runtime Verification**:
   - [ ] Server responds to `GET /` with health check JSON
   - [ ] Widget loads in browser with `?dev=true` showing mock data
   - [ ] No TypeScript errors in the widget

## Common Mistakes to Avoid

### Structural Mistakes:
1. **DO NOT** create custom placeholders - only use the 6 defined ones
2. **DO NOT** forget the `.tpl` extension on template files
3. **DO NOT** hardcode app names - always use `{{APP_NAME}}`
4. **DO NOT** forget to add the template to both `create.js` AND `index.js`
5. **DO NOT** forget to update the README.md
6. **DO NOT** skip the build verification step

### Code Mistakes:
7. **DO NOT** use `try-catch` around imports
8. **DO NOT** add fallback logic - structuredContent is always provided
9. **DO NOT** forget development mode (`?dev=true`) with mock data

### Boilerplate Mistakes (most common):
10. **DO NOT** design custom UIs - use generic list/card/form patterns
11. **DO NOT** create elaborate mock data - use "Item 1", "Item 2", etc.
12. **DO NOT** add domain-specific logic or terminology
13. **DO NOT** spend time on visual design decisions
14. **DO NOT** create complex features - keep it minimal and extensible
15. **DO NOT** over-engineer - the user will customize everything

## Reference: Existing Templates

Copy the **structural patterns** from these templates (not their specific designs):

| Template | Pattern | Copy For |
|----------|---------|----------|
| `templates/carousel/` | Horizontal scroll + detail view | Any browse/select pattern |
| `templates/event-booking/` | List → Detail → Form → Confirm | Any multi-step flow with selection |
| `templates/intake-app/` | Multi-step wizard form | Any data collection flow |
| `templates/restaurant-order/` | Category selection + builder | Any build-your-own pattern |
| `templates/shopify-ecommerce/` | Catalog + detail + checkout | Any purchase flow |

**When creating a new template:**
1. Find the closest existing pattern
2. Copy its file structure
3. Simplify the mock data to generic placeholders
4. Rename components to match the new template type
5. Adjust the MCP tool names and arguments

## Example Workflow

```
User: Create a survey-quiz template for questionnaires

Claude: I'll create a survey-quiz template using a multi-step form pattern.

## Template: survey-quiz

### Pattern: Multi-step form with progress
### Data Structure:
- Generic questions array with `id`, `text`, `type`, `options`
- Simple progress tracking with `currentStep`, `totalSteps`

### MCP Tools:
- `start_<app>_survey`: Returns generic question data
- `submit_<app>_response`: Handles answer submission

This is standard boilerplate with placeholder questions like "Question 1", "Question 2".
You'll customize the actual questions and logic after scaffolding.

Proceed?

User: Yes

Claude: [Creates all .tpl files with generic boilerplate]
[Wires up CLI in create.js and index.js]  
[Updates README.md]
[Runs build verification]

✓ Template created successfully!

To test:
  node mimos-toolkit/bin/mimos-toolkit.js create-from-template survey-quiz \
    --name my-survey --company "My Company" --output ./client-demos
```

## Checklist Before Completion

Before marking the template as complete, verify:

- [ ] All `.tpl` files created in `mimos-toolkit/templates/<template-name>/`
- [ ] Export function added to `mimos-toolkit/src/commands/create.js`
- [ ] Import and routing added to `mimos-toolkit/src/index.js`
- [ ] Template documented in `mimos-toolkit/README.md`
- [ ] Test app created with `create-from-template` command
- [ ] Widget UI builds successfully (`npm run build`)
- [ ] Server starts successfully (`npm start`)
- [ ] Health check returns valid JSON (`curl http://localhost:8000/`)
- [ ] Widget displays mock data with `?dev=true`
- [ ] Test app cleaned up after verification

## Troubleshooting

### Build Failures

**TypeScript errors**: Check that all imports are correct and types are defined properly.

**Missing module**: Ensure `package.json.tpl` includes all required dependencies.

**Vite errors**: Verify `vite.config.ts.tpl` uses the exact content specified.

### Runtime Failures

**Server won't start**: Check `server.js.tpl` for syntax errors and correct imports.

**Widget shows error**: Ensure `structuredContent` is returned correctly from MCP tools.

**Empty widget**: Verify mock data is defined and `?dev=true` path works.

### CLI Failures

**Template not found**: Verify the template directory exists and matches the name in `index.js`.

**Placeholders not replaced**: Ensure placeholders use double curly braces: `{{PLACEHOLDER}}`.