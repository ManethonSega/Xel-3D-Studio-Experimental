// OCCT and Manifold ship Emscripten bindings which generate invokers with
// new Function. Browser hosts may allow Wasm but forbid JS string evaluation.
// Retain the pinned libraries' wire types and destructor handling, using closures.
export function staticBindings(source, strictArity = false) {
  const start = source.indexOf('function createJsInvoker(');
  const end = source.indexOf('return createNamedFunction(humanName,invokerFn)}', start);
  const method = source.indexOf('var functionBody=', source.indexOf('__emval_get_method_caller'));
  const close = source.indexOf('var functionName=`methodCaller', method);
  if (!(start > 0 && end > start && method > end && close > method) ||
      !source.slice(start,end).includes('newFunc(Function,args)') ||
      !source.slice(method,close).includes('newFunc(Function,params)')) {
    throw Error('Review Emscripten bindings before upgrading the CAD libraries.');
  }
  return source.slice(0,start) + `
    function craftInvokerFunction(humanName, types, cls, invoke, target) {
      const first = types[1] !== null && cls !== null ? 1 : 2;
      const stack = usesDestructorStack(types);
      const invokerFn = function(...values) {
        if (${strictArity} && values.length !== types.length-2)
          throwBindingError('Wrong number of arguments for '+humanName);
        const destructors = stack ? [] : null;
        const wired = [];
        for (let i=first; i<types.length; i++)
          wired.push(types[i].toWireType(destructors, i===1 ? this : values[i-2]));
        const result = invoke(target, ...wired);
        if (stack) runDestructors(destructors);
        else for (let i=first; i<types.length; i++) {
          const release=types[i].destructorFunction;
          if (release !== null) release(wired[i-first]);
        }
        if (types[0].name !== 'void') return types[0].fromWireType(result);
      };
      Object.defineProperty(invokerFn,'length',{value:types.length-2});
  ` + source.slice(end,method) + `
    const invokerFunction = (obj, func, ref, ptr) => {
      const values = types.map(type => {
        const value = type.readValueFromPointer(ptr);
        ptr += type.argPackAdvance;
        return value;
      });
      const result = kind===1 ? Reflect.construct(func,values) :
        kind===0 ? func.call(obj,...values) : func.call(...values);
      if (!retType.isVoid) return emval_returnValue(retType,ref,result);
    };
  ` + source.slice(close);
}
