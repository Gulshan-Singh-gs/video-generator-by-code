<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>SciCalc – Advanced Scientific Calculator</title>
    
    <!-- Font and Icons -->
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,400;14..32,500;14..32,600;14..32,700&display=swap" rel="stylesheet" />
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css" />

    <style>
        /* -------------------- Reset & Base -------------------- */
        *,
        *::before,
        *::after {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        :root {
            --bg-primary: #0F172A;
            --bg-surface: #1E293B;
            --accent-blue: #38BDF8;
            --accent-green: #22C55E;
            --glass-bg: rgba(30, 41, 59, 0.55);
            --glass-border: rgba(56, 189, 248, 0.18);
            --text-primary: #F1F5F9;
            --text-secondary: #94A3B8;
            --shadow-lg: 0 25px 50px -12px rgba(0, 0, 0, 0.6);
            --radius: 20px;
            --radius-sm: 12px;
            --transition: 0.25s cubic-bezier(0.4, 0, 0.2, 1);
        }

        html {
            font-size: 16px;
            scroll-behavior: smooth;
        }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 1.5rem;
            background-image: radial-gradient(ellipse at 20% 50%, rgba(56, 189, 248, 0.06) 0%, transparent 60%),
                              radial-gradient(ellipse at 80% 20%, rgba(34, 197, 94, 0.05) 0%, transparent 50%);
            background-attachment: fixed;
        }

        /* -------------------- Glassmorphism Card -------------------- */
        .calculator-wrapper {
            width: 100%;
            max-width: 540px;
            margin: 0 auto;
        }

        .calculator-card {
            background: var(--glass-bg);
            backdrop-filter: blur(16px) saturate(180%);
            -webkit-backdrop-filter: blur(16px) saturate(180%);
            border: 1px solid var(--glass-border);
            border-radius: var(--radius);
            padding: 2rem 1.75rem 2rem 1.75rem;
            box-shadow: var(--shadow-lg), inset 0 1px 0 rgba(255, 255, 255, 0.04);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
        }

        .calculator-card:hover {
            box-shadow: 0 30px 60px -15px rgba(0, 0, 0, 0.7), inset 0 1px 0 rgba(255, 255, 255, 0.06);
        }

        /* -------------------- Header / Brand -------------------- */
        .calc-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 1.75rem;
        }

        .calc-brand {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            font-weight: 600;
            font-size: 1.05rem;
            letter-spacing: -0.01em;
            color: var(--text-primary);
        }

        .calc-brand i {
            color: var(--accent-blue);
            font-size: 1.4rem;
            filter: drop-shadow(0 0 8px rgba(56, 189, 248, 0.3));
        }

        .calc-brand span {
            background: linear-gradient(135deg, var(--accent-blue), var(--accent-green));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }

        .calc-status {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.75rem;
            font-weight: 500;
            color: var(--text-secondary);
            background: rgba(15, 23, 42, 0.5);
            padding: 0.35rem 0.9rem;
            border-radius: 100px;
            border: 1px solid rgba(255, 255, 255, 0.04);
        }

        .status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: var(--accent-green);
            display: inline-block;
            animation: pulse-dot 2s infinite;
        }

        @keyframes pulse-dot {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.5; transform: scale(0.85); }
        }

        /* -------------------- Display -------------------- */
        .display-section {
            background: rgba(15, 23, 42, 0.5);
            border-radius: var(--radius-sm);
            padding: 0.25rem 1.25rem 0.25rem 1.25rem;
            margin-bottom: 1.75rem;
            border: 1px solid rgba(255, 255, 255, 0.03);
            transition: border-color 0.2s;
        }

        .display-section:focus-within {
            border-color: rgba(56, 189, 248, 0.3);
        }

        .display-expression {
            font-size: 1rem;
            font-weight: 400;
            color: var(--text-secondary);
            min-height: 1.8rem;
            padding: 0.6rem 0 0.1rem 0;
            text-align: right;
            word-break: break-all;
            letter-spacing: 0.01em;
            font-family: 'Inter', monospace;
        }

        .display-result {
            font-size: 2.4rem;
            font-weight: 600;
            color: var(--text-primary);
            text-align: right;
            padding: 0.1rem 0 0.6rem 0;
            min-height: 3.8rem;
            letter-spacing: -0.02em;
            font-variant-numeric: tabular-nums;
            transition: color 0.2s;
            font-family: 'Inter', monospace;
        }

        .display-result.error {
            color: #F87171;
        }

        /* -------------------- Button Grid -------------------- */
        .button-grid {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 0.7rem;
        }

        /* -------------------- Button Base -------------------- */
        .btn {
            font-family: 'Inter', sans-serif;
            font-size: 1.05rem;
            font-weight: 500;
            padding: 0.9rem 0.2rem;
            border: none;
            border-radius: var(--radius-sm);
            background: rgba(255, 255, 255, 0.04);
            color: var(--text-primary);
            cursor: pointer;
            transition: all 0.15s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.3rem;
            backdrop-filter: blur(4px);
            -webkit-backdrop-filter: blur(4px);
            border: 1px solid rgba(255, 255, 255, 0.02);
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
            user-select: none;
            -webkit-tap-highlight-color: transparent;
            position: relative;
            overflow: hidden;
        }

        .btn:active {
            transform: scale(0.95);
        }

        .btn i {
            font-size: 0.9rem;
            opacity: 0.8;
        }

        /* ---- Number buttons ---- */
        .btn-number {
            background: rgba(255, 255, 255, 0.06);
            border-color: rgba(255, 255, 255, 0.04);
        }

        .btn-number:hover {
            background: rgba(255, 255, 255, 0.10);
            border-color: rgba(255, 255, 255, 0.08);
        }

        /* ---- Operator buttons ---- */
        .btn-operator {
            background: rgba(56, 189, 248, 0.12);
            color: var(--accent-blue);
            border-color: rgba(56, 189, 248, 0.08);
        }

        .btn-operator:hover {
            background: rgba(56, 189, 248, 0.20);
            border-color: rgba(56, 189, 248, 0.20);
        }

        /* ---- Function buttons (sin, cos, etc.) ---- */
        .btn-function {
            background: rgba(34, 197, 94, 0.08);
            color: var(--accent-green);
            border-color: rgba(34, 197, 94, 0.06);
            font-size: 0.85rem;
            font-weight: 600;
        }

        .btn-function:hover {
            background: rgba(34, 197, 94, 0.18);
            border-color: rgba(34, 197, 94, 0.18);
        }

        /* ---- Special: clear, backspace, equals ---- */
        .btn-clear {
            background: rgba(248, 113, 113, 0.12);
            color: #F87171;
            border-color: rgba(248, 113, 113, 0.08);
        }

        .btn-clear:hover {
            background: rgba(248, 113, 113, 0.22);
            border-color: rgba(248, 113, 113, 0.20);
        }

        .btn-backspace {
            background: rgba(251, 191, 36, 0.10);
            color: #FBBF24;
            border-color: rgba(251, 191, 36, 0.06);
        }

        .btn-backspace:hover {
            background: rgba(251, 191, 36, 0.20);
            border-color: rgba(251, 191, 36, 0.16);
        }

        .btn-equals {
            background: linear-gradient(135deg, var(--accent-blue), #0EA5E9);
            color: #0F172A;
            font-weight: 700;
            font-size: 1.3rem;
            border: none;
            box-shadow: 0 4px 16px rgba(56, 189, 248, 0.25);
        }

        .btn-equals:hover {
            transform: translateY(-1px);
            box-shadow: 0 8px 28px rgba(56, 189, 248, 0.35);
            background: linear-gradient(135deg, #0EA5E9, #38BDF8);
        }

        .btn-equals:active {
            transform: scale(0.94);
        }

        /* ---- Span 2 columns ---- */
        .btn-span-2 {
            grid-column: span 2;
        }

        /* ---- Responsive adjustments ---- */
        @media (max-width: 540px) {
            body { padding: 0.75rem; }
            .calculator-card { padding: 1.25rem 1rem; border-radius: 16px; }
            .display-result { font-size: 1.9rem; min-height: 3.2rem; }
            .display-expression { font-size: 0.9rem; }
            .button-grid { gap: 0.5rem; }
            .btn { font-size: 0.95rem; padding: 0.8rem 0.1rem; border-radius: 10px; }
            .btn-function { font-size: 0.75rem; }
            .calc-brand { font-size: 0.95rem; }
            .calc-status { font-size: 0.65rem; padding: 0.25rem 0.7rem; }
        }

        @media (max-width: 400px) {
            .button-grid { gap: 0.35rem; }
            .btn { font-size: 0.8rem; padding: 0.65rem 0.1rem; border-radius: 8px; }
            .btn-function { font-size: 0.65rem; }
            .btn-equals { font-size: 1.1rem; }
            .display-result { font-size: 1.6rem; }
        }

        /* ---- Focus-visible for accessibility ---- */
        .btn:focus-visible {
            outline: 2px solid var(--accent-blue);
            outline-offset: 2px;
        }

        /* -------------------- Footer / Keyboard hint -------------------- */
        .calc-footer {
            margin-top: 1.5rem;
            display: flex;
            justify-content: center;
            font-size: 0.7rem;
            color: var(--text-secondary);
            letter-spacing: 0.02em;
            opacity: 0.6;
            gap: 0.75rem;
            flex-wrap: wrap;
        }

        .calc-footer kbd {
            background: rgba(255, 255, 255, 0.06);
            padding: 0.1rem 0.5rem;
            border-radius: 4px;
            font-family: 'Inter', monospace;
            font-size: 0.65rem;
            color: var(--text-secondary);
            border: 1px solid rgba(255, 255, 255, 0.04);
        }

        /* ---- Smooth appear animation ---- */
        .calculator-card {
            animation: fadeUp 0.6s ease both;
        }

        @keyframes fadeUp {
            from {
                opacity: 0;
                transform: translateY(24px) scale(0.97);
            }
            to {
                opacity: 1;
                transform: translateY(0) scale(1);
            }
        }

        /* ---- ripple effect for buttons (optional micro-interaction) ---- */
        .btn::after {
            content: '';
            position: absolute;
            inset: 0;
            border-radius: inherit;
            background: radial-gradient(circle at var(--x, 50%) var(--y, 50%), rgba(255,255,255,0.10), transparent 60%);
            opacity: 0;
            transition: opacity 0.3s;
            pointer-events: none;
        }

        .btn:hover::after {
            opacity: 1;
        }
    </style>
</head>
<body>
    <div class="calculator-wrapper" role="application" aria-label="Scientific Calculator">
        <div class="calculator-card">

            <!-- Header -->
            <header class="calc-header">
                <div class="calc-brand">
                    <i class="fas fa-calculator" aria-hidden="true"></i>
                    <span>SciCalc</span>
                </div>
                <div class="calc-status">
                    <span class="status-dot" aria-hidden="true"></span>
                    <span>Ready</span>
                </div>
            </header>

            <!-- Display -->
            <section class="display-section" aria-label="Calculator display">
                <div class="display-expression" id="expressionDisplay" aria-live="polite"></div>
                <div class="display-result" id="resultDisplay" aria-live="assertive">0</div>
            </section>

            <!-- Button Grid -->
            <section class="button-grid" role="group" aria-label="Calculator buttons">

                <!-- Row 1: Scientific functions -->
                <button class="btn btn-function" data-action="sin">sin</button>
                <button class="btn btn-function" data-action="cos">cos</button>
                <button class="btn btn-function" data-action="tan">tan</button>
                <button class="btn btn-function" data-action="log">log</button>
                <button class="btn btn-function" data-action="ln">ln</button>

                <!-- Row 2: Memory / extra -->
                <button class="btn btn-function" data-action="sqrt">√</button>
                <button class="btn btn-function" data-action="square">x²</button>
                <button class="btn btn-function" data-action="cube">x³</button>
                <button class="btn btn-function" data-action="factorial">x!</button>
                <button class="btn btn-function" data-action="pi">π</button>

                <!-- Row 3: Clear, backspace, operators -->
                <button class="btn btn-clear" data-action="clear">AC</button>
                <button class="btn btn-backspace" data-action="backspace"><i class="fas fa-delete-left" aria-hidden="true"></i></button>
                <button class="btn btn-operator" data-action="operator" data-value="(">(</button>
                <button class="btn btn-operator" data-action="operator" data-value=")">)</button>
                <button class="btn btn-operator" data-action="operator" data-value="/"><i class="fas fa-divide" aria-hidden="true"></i></button>

                <!-- Row 4: Numbers 7-9, * -->
                <button class="btn btn-number" data-action="number" data-value="7">7</button>
                <button class="btn btn-number" data-action="number" data-value="8">8</button>
                <button class="btn btn-number" data-action="number" data-value="9">9</button>
                <button class="btn btn-operator" data-action="operator" data-value="*"><i class="fas fa-times" aria-hidden="true"></i></button>
                <button class="btn btn-operator" data-action="operator" data-value="-"><i class="fas fa-minus" aria-hidden="true"></i></button>

                <!-- Row 5: Numbers 4-6, + -->
                <button class="btn btn-number" data-action="number" data-value="4">4</button>
                <button class="btn btn-number" data-action="number" data-value="5">5</button>
                <button class="btn btn-number" data-action="number" data-value="6">6</button>
                <button class="btn btn-operator" data-action="operator" data-value="+"><i class="fas fa-plus" aria-hidden="true"></i></button>
                <button class="btn btn-operator" data-action="operator" data-value="%"><i class="fas fa-percent" aria-hidden="true"></i></button>

                <!-- Row 6: Numbers 1-3, equals (span 2) -->
                <button class="btn btn-number" data-action="number" data-value="1">1</button>
                <button class="btn btn-number" data-action="number" data-value="2">2</button>
                <button class="btn btn-number" data-action="number" data-value="3">3</button>
                <button class="btn btn-equals btn-span-2" data-action="equals"><i class="fas fa-equals" aria-hidden="true"></i> =</button>

                <!-- Row 7: 0, ., negative, etc. -->
                <button class="btn btn-number btn-span-2" data-action="number" data-value="0">0</button>
                <button class="btn btn-number" data-action="number" data-value=".">.</button>
                <button class="btn btn-function" data-action="negate">±</button>
                <button class="btn btn-operator" data-action="operator" data-value="^">x^y</button>

            </section>

            <!-- Footer -->
            <footer class="calc-footer">
                <span><kbd>⌘</kbd> + <kbd>Enter</kbd> evaluate</span>
                <span><kbd>Esc</kbd> clear</span>
                <span><kbd>⌫</kbd> backspace</span>
            </footer>
        </div>
    </div>

    <script>
        // ------------------------------------------------------------
        //  SciCalc – Full Calculator Logic
        //  State machine with expression builder, safe eval, and history
        // ------------------------------------------------------------
        (function() {
            'use strict';

            // ----- DOM refs -----
            const expressionDisplay = document.getElementById('expressionDisplay');
            const resultDisplay = document.getElementById('resultDisplay');

            // ----- State -----
            let expression = '';          // raw expression string for display
            let currentValue = '0';       // current number being typed
            let result = 0;
            let justEvaluated = false;
            let errorState = false;

            // ----- Constants -----
            const MAX_EXPR_LENGTH = 80;

            // ----- Helper: update UI -----
            function updateDisplay() {
                let expr = expression;
                // If expression is empty, show placeholder
                if (!expr && currentValue === '0' && !justEvaluated) {
                    expressionDisplay.textContent = '\u00A0'; // non-breaking space
                } else {
                    // Build full display: expression + currentValue if not evaluated
                    let displayExpr = expr;
                    if (!justEvaluated && currentValue !== '0' && currentValue !== '') {
                        // If expression ends with an operator, just append current value
                        // else we show expression + current value (but careful with duplicates)
                        const lastChar = expr.trim().slice(-1);
                        const isOperator = /[+\-*/%^()]$/.test(lastChar);
                        if (isOperator || expr === '') {
                            displayExpr = expr + currentValue;
                        } else {
                            // If we have an expression and current value, we need to combine
                            // but avoid duplication if current value already part of expression
                            // Simple approach: if expression is not empty and currentValue not empty,
                            // and the last token in expression is not already currentValue, append.
                            const tokens = expr.split(/([\+\-\*\/%\(\)\^])/).filter(t => t.trim() !== '');
                            const lastToken = tokens.length > 0 ? tokens[tokens.length - 1] : '';
                            if (lastToken !== currentValue && !justEvaluated) {
                                displayExpr = expr + currentValue;
                            } else {
                                displayExpr = expr;
                            }
                        }
                    } else if (justEvaluated && result !== undefined && !isNaN(result)) {
                        displayExpr = expr + ' = ' + result;
                    } else if (justEvaluated && isNaN(result)) {
                        displayExpr = expr + ' = Error';
                    }
                    // Trim excessive spaces
                    displayExpr = displayExpr.replace(/\s+/g, ' ').trim();
                    expressionDisplay.textContent = displayExpr || '\u00A0';
                }

                // Result display
                if (errorState) {
                    resultDisplay.textContent = 'Error';
                    resultDisplay.classList.add('error');
                } else if (justEvaluated && result !== undefined && !isNaN(result)) {
                    // Format result: avoid floating point noise
                    const strResult = String(result);
                    if (strResult.length > 16) {
                        resultDisplay.textContent = result.toExponential(8);
                    } else {
                        resultDisplay.textContent = strResult;
                    }
                    resultDisplay.classList.remove('error');
                } else if (justEvaluated && isNaN(result)) {
                    resultDisplay.textContent = 'Error';
                    resultDisplay.classList.add('error');
                } else {
                    // Show current value or 0
                    const displayVal = currentValue || '0';
                    resultDisplay.textContent = displayVal;
                    resultDisplay.classList.remove('error');
                }
            }

            // ----- Safe expression evaluator -----
            function evaluateExpression(expr) {
                try {
                    // Replace mathematical constants and functions
                    let sanitized = expr
                        .replace(/π/g, Math.PI)
                        .replace(/sin\(/g, 'Math.sin(')
                        .replace(/cos\(/g, 'Math.cos(')
                        .replace(/tan\(/g, 'Math.tan(')
                        .replace(/log\(/g, 'Math.log10(')
                        .replace(/ln\(/g, 'Math.log(')
                        .replace(/sqrt\(/g, 'Math.sqrt(')
                        .replace(/square\(/g, 'Math.pow(')
                        .replace(/cube\(/g, 'Math.pow(')
                        .replace(/factorial\(/g, 'factorial(')
                        .replace(/negate\(/g, 'negate(')
                        // Handle x², x³ as Math.pow(x,2), Math.pow(x,3)
                        .replace(/(\d+)²/g, 'Math.pow($1,2)')
                        .replace(/(\d+)³/g, 'Math.pow($1,3)')
                        // Handle ^ operator
                        .replace(/\^/g, '**');

                    // Support factorial via custom function
                    // We'll inject a factorial function in the eval scope
                    const factorialFn = function(n) {
                        if (n < 0) return NaN;
                        if (n === 0 || n === 1) return 1;
                        if (n > 170) return Infinity;
                        let result = 1;
                        for (let i = 2; i <= n; i++) result *= i;
                        return result;
                    };

                    // Negate function
                    const negateFn = function(x) { return -x; };

                    // Evaluate using Function constructor (safer than eval)
                    const fn = new Function(
                        'factorial',
                        'negate',
                        `"use strict"; return (${sanitized});`
                    );
                    const val = fn(factorialFn, negateFn);

                    if (typeof val !== 'number' || !isFinite(val)) {
                        return NaN;
                    }
                    // Round to avoid floating point noise
                    if (Number.isInteger(val)) return val;
                    return parseFloat(val.toPrecision(12));
                } catch (e) {
                    return NaN;
                }
            }

            // ----- Core actions -----
            function appendNumber(value) {
                if (errorState) {
                    clearAll();
                }
                if (justEvaluated) {
                    // Start fresh after evaluation
                    expression = '';
                    currentValue = '';
                    justEvaluated = false;
                    result = 0;
                }
                if (value === '.' && currentValue.includes('.')) return;
                if (currentValue === '0' && value !== '.') {
                    currentValue = value;
                } else {
                    currentValue += value;
                }
                updateDisplay();
            }

            function appendOperator(op) {
                if (errorState) {
                    clearAll();
                }
                if (justEvaluated && result !== undefined && !isNaN(result)) {
                    // Use result as first operand
                    expression = String(result);
                    currentValue = '';
                    justEvaluated = false;
                }
                // If currentValue is empty, but expression is not, replace last operator
                if (currentValue === '' && expression.length > 0) {
                    const lastChar = expression.trim().slice(-1);
                    if (/[+\-*/%^()]/.test(lastChar)) {
                        expression = expression.slice(0, -1);
                    }
                }
                // Append operator
                if (currentValue !== '' || expression === '') {
                    expression += currentValue;
                    currentValue = '';
                }
                expression += op;
                updateDisplay();
            }

            function appendFunction(func) {
                if (errorState) {
                    clearAll();
                }
                if (justEvaluated) {
                    // Apply function to result
                    const val = result;
                    expression = '';
                    currentValue = String(val);
                    justEvaluated = false;
                }
                // If we have a current value, wrap it: e.g., sin(45)
                if (currentValue !== '') {
                    const val = currentValue;
                    currentValue = '';
                    expression += func + '(' + val + ')';
                } else {
                    // If expression is empty, insert placeholder
                    if (expression === '') {
                        expression = func + '(';
                    } else {
                        expression += func + '(';
                    }
                }
                updateDisplay();
            }

            function appendConstant(constant) {
                if (errorState) {
                    clearAll();
                }
                if (justEvaluated) {
                    expression = '';
                    currentValue = '';
                    justEvaluated = false;
                }
                if (currentValue !== '') {
                    // Append constant after current value
                    expression += currentValue;
                    currentValue = '';
                }
                expression += constant;
                updateDisplay();
            }

            function evaluate() {
                if (errorState) {
                    clearAll();
                    return;
                }
                // Build full expression
                let fullExpr = expression;
                if (currentValue !== '' && !justEvaluated) {
                    fullExpr += currentValue;
                }
                if (fullExpr === '' || fullExpr === '0') {
                    result = 0;
                    justEvaluated = true;
                    updateDisplay();
                    return;
                }
                // Check for trailing operator
                const trimmed = fullExpr.trim();
                const lastChar = trimmed.slice(-1);
                if (/[+\-*/%^()]/.test(lastChar)) {
                    // Remove trailing operator
                    fullExpr = trimmed.slice(0, -1);
                }
                // Evaluate
                const evalResult = evaluateExpression(fullExpr);
                if (isNaN(evalResult) || !isFinite(evalResult)) {
                    errorState = true;
                    result = NaN;
                    justEvaluated = true;
                    updateDisplay();
                    return;
                }
                result = evalResult;
                errorState = false;
                justEvaluated = true;
                // Keep expression for display
                expression = fullExpr;
                currentValue = '';
                updateDisplay();
            }

            function clearAll() {
                expression = '';
                currentValue = '0';
                result = 0;
                justEvaluated = false;
                errorState = false;
                updateDisplay();
            }

            function backspace() {
                if (errorState) {
                    clearAll();
                    return;
                }
                if (justEvaluated) {
                    clearAll();
                    return;
                }
                if (currentValue.length > 0) {
                    currentValue = currentValue.slice(0, -1);
                    if (currentValue === '') currentValue = '0';
                    updateDisplay();
                } else if (expression.length > 0) {
                    expression = expression.slice(0, -1);
                    updateDisplay();
                }
            }

            function negateNumber() {
                if (errorState) {
                    clearAll();
                }
                if (justEvaluated) {
                    // Negate the result
                    if (!isNaN(result)) {
                        result = -result;
                        expression = String(result);
                        currentValue = '';
                        justEvaluated = true;
                        updateDisplay();
                    }
                    return;
                }
                if (currentValue !== '' && currentValue !== '0') {
                    if (currentValue.startsWith('-')) {
                        currentValue = currentValue.slice(1);
                    } else {
                        currentValue = '-' + currentValue;
                    }
                    updateDisplay();
                } else if (expression !== '') {
                    // Negate the last number in expression (simplified)
                    // For simplicity, we'll just negate the whole expression
                    if (expression.startsWith('-')) {
                        expression = expression.slice(1);
                    } else {
                        expression = '-' + expression;
                    }
                    updateDisplay();
                }
            }

            // ----- Factorial helper (for eval) -----
            // We inject factorial via Function constructor, but we also need it for display
            // Not needed beyond eval.

            // ----- Keyboard support -----
            function handleKeyboard(e) {
                const key = e.key;
                // Prevent default for calculator keys
                const controlKeys = ['Enter', 'Escape', 'Backspace', 'Delete', 'Tab'];
                if (controlKeys.includes(key) || /^[0-9+\-*/%.()^]$/.test(key)) {
                    e.preventDefault();
                }

                if (key >= '0' && key <= '9') {
                    appendNumber(key);
                } else if (key === '.') {
                    appendNumber('.');
                } else if (key === '+') {
                    appendOperator('+');
                } else if (key === '-') {
                    appendOperator('-');
                } else if (key === '*') {
                    appendOperator('*');
                } else if (key === '/') {
                    appendOperator('/');
                } else if (key === '%') {
                    appendOperator('%');
                } else if (key === '^') {
                    appendOperator('^');
                } else if (key === '(') {
                    appendOperator('(');
                } else if (key === ')') {
                    appendOperator(')');
                } else if (key === 'Enter' || key === '=') {
                    evaluate();
                } else if (key === 'Escape') {
                    clearAll();
                } else if (key === 'Backspace') {
                    backspace();
                } else if (key === 'Delete') {
                    clearAll();
                }
            }

            // ----- Event binding -----
            function init() {
                // Button clicks via data-action
                document.querySelectorAll('.btn').forEach(btn => {
                    btn.addEventListener('click', function(e) {
                        const action = this.dataset.action;
                        const value = this.dataset.value || '';

                        // Ripple effect (set mouse coords)
                        const rect = this.getBoundingClientRect();
                        const x = ((e.clientX - rect.left) / rect.width) * 100;
                        const y = ((e.clientY - rect.top) / rect.height) * 100;
                        this.style.setProperty('--x', x + '%');
                        this.style.setProperty('--y', y + '%');

                        switch (action) {
                            case 'number':
                                appendNumber(value);
                                break;
                            case 'operator':
                                appendOperator(value);
                                break;
                            case 'function':
                                // sin, cos, tan, log, ln, sqrt, square, cube, factorial, pi, negate
                                if (value === 'pi') {
                                    appendConstant('π');
                                } else if (value === 'negate') {
                                    negateNumber();
                                } else if (value === 'square') {
                                    // Handle x²: wrap current value with square
                                    if (currentValue !== '') {
                                        const val = currentValue;
                                        currentValue = '';
                                        expression += 'square(' + val + ',2)';
                                    } else {
                                        expression += 'square(';
                                    }
                                    updateDisplay();
                                } else if (value === 'cube') {
                                    if (currentValue !== '') {
                                        const val = currentValue;
                                        currentValue = '';
                                        expression += 'cube(' + val + ',3)';
                                    } else {
                                        expression += 'cube(';
                                    }
                                    updateDisplay();
                                } else if (value === 'factorial') {
                                    appendFunction('factorial');
                                } else {
                                    // sin, cos, tan, log, ln, sqrt
                                    appendFunction(value);
                                }
                                break;
                            case 'clear':
                                clearAll();
                                break;
                            case 'backspace':
                                backspace();
                                break;
                            case 'equals':
                                evaluate();
                                break;
                            default:
                                break;
                        }
                    });
                });

                // Keyboard events
                document.addEventListener('keydown', handleKeyboard);

                // Initial display
                clearAll();
            }

            // ----- Start -----
            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', init);
            } else {
                init();
            }

        })();
    </script>
</body>
</html>