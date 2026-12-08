// Parse a restricted mathematical grammar without evaluating editor content.
const FUNCTIONS = new Set(["sin", "cos", "tan", "sqrt", "ln", "log", "exp", "abs"]);
const NAMES = new Set(["x", "pi", "e"]);
const LIMIT = 4096;

class CodecError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

// Lex every character, retaining structural groups and rejecting unknown commands.
function tokenize(source, latex) {
  if (source.length > LIMIT) throw new CodecError("unsupported", "Use at most 4096 characters in the function.");
  const tokens = [];
  let index = 0;
  while (index < source.length) {
    if (tokens.length > 512) throw new CodecError("unsupported", "Reduce the length of this expression.");
    const char = source[index];
    if (/\s/.test(char)) { index++; continue; }
    if (latex && char === "\\") {
      const command = /^\\([a-zA-Z]+|.)/.exec(source.slice(index));
      if (!command) throw new CodecError("incomplete", "Complete the LaTeX command.");
      index += command[0].length;
      const name = command[1];
      if (["left", "right", "mleft", "mright", "displaystyle", "textstyle", ",", ";", ":", "!", " ", "quad", "qquad"].includes(name)) continue;
      if (["placeholder", "placeholderSymbol"].includes(name)) throw new CodecError("incomplete", "Complete the empty math template before calculating.");
      if (["operatorname", "mathrm"].includes(name)) {
        const word = /^\{([a-zA-Z]+)\}/.exec(source.slice(index));
        if (!word) throw new CodecError("unsupported", "Use a supported function or constant.");
        index += word[0].length;
        if (!FUNCTIONS.has(word[1]) && !NAMES.has(word[1])) throw new CodecError("unsupported", `Unsupported name: ${word[1]}.`);
        tokens.push({ kind: FUNCTIONS.has(word[1]) ? "function" : "name", value: word[1] });
      } else if (["frac", "dfrac", "tfrac"].includes(name)) tokens.push({ kind: "fraction" });
      else if (FUNCTIONS.has(name)) tokens.push({ kind: name === "sqrt" ? "root" : "function", value: name });
      else if (name === "pi" || name === "exponentialE") tokens.push({ kind: "name", value: name === "pi" ? "pi" : "e" });
      else if (["cdot", "times", "div", "lparen", "rparen"].includes(name)) tokens.push({ kind: ({ cdot: "*", times: "*", div: "/", lparen: "(", rparen: ")" })[name] });
      else throw new CodecError("unsupported", `The solver does not support \\${name}.`);
      continue;
    }
    const number = (latex ? /^(?:\d+(?:\.\d*)?|\.\d+)/ : /^(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?/).exec(source.slice(index));
    if (number) {
      if (!Number.isFinite(Number(number[0]))) throw new CodecError("unsupported", "Number literals must be finite.");
      tokens.push({ kind: "number", value: number[0] }); index += number[0].length; continue;
    }
    const word = (latex ? /^(?:x|e|pi)|^[a-zA-Z]+/ : /^[a-zA-Z_][a-zA-Z_0-9]*/).exec(source.slice(index));
    if (word) {
      const name = word[0];
      if (!NAMES.has(name) && !FUNCTIONS.has(name)) throw new CodecError("unsupported", `Unsupported name '${name}'; use x, pi, e or a supported function.`);
      tokens.push({ kind: FUNCTIONS.has(name) ? "function" : "name", value: name }); index += name.length; continue;
    }
    const operator = ({ "−": "-", "×": "*", "·": "*", "÷": "/", "π": "name" })[char] || char;
    if (operator === "name") tokens.push({ kind: "name", value: "pi" });
    else if ((latex ? "+-*/^(){}" : "+-*/^()").includes(operator)) tokens.push({ kind: operator });
    else if (char === "." && latex) throw new CodecError("incomplete", "Complete the number or closing parenthesis.");
    else throw new CodecError("unsupported", `Unsupported symbol '${char}'. Use arithmetic and functions of x.`);
    index++;
  }
  tokens.push({ kind: "end" });
  return tokens;
}

// Parse sums, products, signs, powers, functions and nested LaTeX templates.
class Parser {
  constructor(source, latex) { this.tokens = tokenize(source, latex); this.index = 0; this.depth = 0; this.latex = latex; }
  get current() { return this.tokens[this.index]; }
  take() { return this.tokens[this.index++]; }
  fail(message = "Finish the expression before calculating.") { throw new CodecError("incomplete", message); }
  parse() {
    const result = this.sum();
    if (this.current.kind !== "end") throw new CodecError("unsupported", "Check the operators and grouping in the expression.");
    return result;
  }
  sum() {
    let left = this.product();
    while (["+", "-"].includes(this.current.kind)) left = { kind: "binary", op: this.take().kind, left, right: this.product() };
    return left;
  }
  product() {
    let left = this.unary();
    while (true) {
      if (["*", "/"].includes(this.current.kind)) left = { kind: "binary", op: this.take().kind, left, right: this.unary() };
      else if (["number", "name", "function", "fraction", "root", "(", "{"].includes(this.current.kind)) {
        if (left.kind === "number" && this.current.kind === "number") throw new CodecError("unsupported", "Separate numbers with an operator.");
        left = { kind: "binary", op: "*", left, right: this.unary() };
      } else return left;
    }
  }
  unary() {
    if (++this.depth > 64) throw new CodecError("unsupported", "Reduce the nesting in this expression.");
    let result;
    if (["+", "-"].includes(this.current.kind)) result = { kind: "unary", op: this.take().kind, value: this.unary() };
    else result = this.power();
    this.depth--;
    return result;
  }
  power() {
    let left = this.primary();
    if (this.current.kind === "^") {
      this.take();
      const right = this.latex ? this.script() : this.unary();
      left = { kind: "binary", op: "^", left, right };
    }
    return left;
  }
  script() {
    if (++this.depth > 64) throw new CodecError("unsupported", "Reduce the nesting in this expression.");
    let result;
    if (this.current.kind === "{") result = this.group("{", "}");
    else if (["+", "-"].includes(this.current.kind)) result = { kind: "unary", op: this.take().kind, value: this.script() };
    else if (this.current.kind === "number" && this.current.value.length > 1) {
      const value = this.current.value[0];
      this.current.value = this.current.value.slice(1);
      result = { kind: "number", value };
    } else result = this.primary();
    this.depth--;
    return result;
  }
  group(open, close) {
    if (this.current.kind !== open) this.fail("Complete the fraction, root or grouped expression.");
    this.take();
    const value = this.sum();
    if (this.current.kind !== close) this.fail("Close the parentheses or complete the math template.");
    this.take();
    return { kind: "group", value };
  }
  primary() {
    const token = this.current;
    if (["number", "name"].includes(token.kind)) return this.take();
    if (token.kind === "(") return this.group("(", ")");
    if (token.kind === "{") return this.group("{", "}");
    if (token.kind === "fraction") {
      this.take();
      const left = this.group("{", "}");
      return { kind: "binary", op: "/", left, right: this.group("{", "}") };
    }
    if (token.kind === "root") { this.take(); return { kind: "call", name: "sqrt", value: this.group("{", "}") }; }
    if (token.kind === "function") {
      this.take();
      if (!this.latex && this.current.kind !== "(") this.fail(`Use ${token.value}(x) with a complete argument.`);
      if (this.current.kind === "^") throw new CodecError("unsupported", "Apply the power to a parenthesized function, for example (sin(x))^2.");
      return { kind: "call", name: token.value, value: this.current.kind === "(" ? this.group("(", ")") : this.unary() };
    }
    this.fail();
  }
}

// Remove structural brace wrappers before serializing with explicit precedence.
function ungroup(node) { return node.kind === "group" ? ungroup(node.value) : node; }

// Serialize a syntax tree into the Python parser's restricted grammar.
function backend(node, minimum = 0) {
  node = ungroup(node);
  if (node.kind === "number" || node.kind === "name") return node.value;
  if (node.kind === "call") return `${node.name}(${backend(node.value)})`;
  const precedence = node.kind === "unary" ? 3 : ({ "+": 1, "-": 1, "*": 2, "/": 2, "^": 4 })[node.op];
  let result;
  if (node.kind === "unary") result = `${node.op}${backend(node.value, 3)}`;
  else if (node.op === "/") result = `(${backend(node.left)})/(${backend(node.right)})`;
  else if (node.op === "^") result = `${backend(node.left, 5)}^(${backend(node.right)})`;
  else result = `${backend(node.left, precedence)}${node.op}${backend(node.right, precedence + 1)}`;
  return precedence < minimum ? `(${result})` : result;
}

// Render the same parsed plain-expression tree as editable LaTeX.
function toLatex(node) {
  if (node.kind === "number") {
    const [mantissa, exponent] = node.value.toLowerCase().split("e");
    return exponent === undefined ? mantissa : `${mantissa}\\cdot 10^{${exponent}}`;
  }
  if (node.kind === "name") return node.value === "pi" ? "\\pi " : node.value;
  if (node.kind === "group") return `\\left(${toLatex(node.value)}\\right)`;
  if (node.kind === "unary") return `${node.op}${toLatex(node.value)}`;
  if (node.kind === "call") return node.name === "sqrt" ? `\\sqrt{${toLatex(ungroup(node.value))}}` : `\\${node.name === "abs" ? "operatorname{abs}" : node.name}\\left(${toLatex(ungroup(node.value))}\\right)`;
  if (node.op === "/") return `\\frac{${toLatex(ungroup(node.left))}}{${toLatex(ungroup(node.right))}}`;
  if (node.op === "^") return `${toLatex(node.left)}^{${toLatex(ungroup(node.right))}}`;
  return `${toLatex(node.left)}${node.op === "*" ? "\\cdot " : node.op}${toLatex(node.right)}`;
}

// Return current content only; invalid or unfinished documents never retain old values.
export function decodeLatex(latex) {
  if (!latex.trim()) return { latex, expression: null, status: "empty", message: null };
  try {
    const expression = backend(new Parser(latex, true).parse());
    return { latex, expression, status: "valid", message: null };
  } catch (error) {
    if (!(error instanceof CodecError)) throw error;
    return { latex, expression: null, status: error.status, message: error.message };
  }
}

// Migrate complete existing backend expressions without ASCIIMath or evaluation.
export function expressionToLatex(expression) {
  if (!expression.trim()) return "";
  return toLatex(new Parser(expression, false).parse());
}
