# ===== Stage 1: Dependencies =====
# Use a specific Node.js version for consistency
FROM node:20-alpine AS deps
WORKDIR /app

# Copy package.json and lock file
COPY package.json package-lock.json ./

# Install dependencies
RUN npm install

# ===== Stage 2: Builder =====
FROM node:20-alpine AS builder
WORKDIR /app

# Copy dependencies from the 'deps' stage
COPY --from=deps /app/node_modules ./node_modules
# Copy the rest of your application code
COPY . .

# Build the Next.js application for production
RUN npm run build

# ===== Stage 3: Runner (Production) =====
FROM node:20-alpine AS runner
WORKDIR /app

# Copy the built application from the 'builder' stage
COPY --from=builder /app/public ./public
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/package.json ./package.json

# Expose the port Next.js runs on
EXPOSE 3000

# Command to start the application
CMD ["npm", "start"]