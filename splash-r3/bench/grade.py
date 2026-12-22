import ast,itertools,sys,resource
resource.setrlimit(resource.RLIMIT_CPU,(3,3))
code=sys.stdin.read();assert len(code)<6000
name=sys.argv[1];assert name in ['gain','peak']
tree=ast.parse(code)
f,=tree.body
assert isinstance(f,ast.FunctionDef) and f.name==name and not f.decorator_list and not f.returns and not getattr(f,'type_params',[]) and not f.args.defaults and not f.args.kw_defaults
assert not f.args.vararg and not f.args.kwarg and len(f.args.args)==1 and f.args.args[0].arg=='xs' and not f.args.args[0].annotation
allowed=(ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.For,ast.Assign,ast.AugAssign,ast.Name,ast.Compare,ast.Subscript,ast.Slice,ast.Constant,ast.BinOp,ast.UnaryOp,ast.BoolOp,ast.If,ast.IfExp,ast.Call,ast.Load,ast.Store,ast.Add,ast.Sub,ast.USub,ast.And,ast.Or,ast.Not,ast.Lt,ast.Gt,ast.LtE,ast.GtE,ast.Eq,ast.NotEq,ast.Tuple,ast.Continue,ast.Pass,ast.Break,ast.Is,ast.IsNot)
safe={'min':min,'max':max,'len':len,'range':range}
for n in ast.walk(tree):
 assert isinstance(n,allowed),type(n).__name__
 if isinstance(n,ast.Name):assert not n.id.startswith('_') and (n.id not in safe or isinstance(n.ctx,ast.Load))
 if isinstance(n,ast.Call):assert isinstance(n.func,ast.Name) and n.func.id in safe
 if isinstance(n,ast.Constant):assert n.value is None or (isinstance(n.value,int) and abs(n.value)<10**6)
 if isinstance(n,ast.FunctionDef):assert n is f
 if isinstance(n,ast.Subscript):assert isinstance(n.ctx,ast.Load)
ns={'__builtins__':safe}
exec(compile(tree,'<qa>','exec'),ns)
cases=[list(v) for i in range(6) for v in itertools.product([-2,0,3],repeat=i)]+[[8,5,3],[3,6,-1,3,-7,5,12]]
for x in cases:
 expected=max([0]+[x[j]-x[i] for i in range(len(x)) for j in range(i+1,len(x))]) if name=='gain' else max((sum(x[i:j+1]) for i in range(len(x)) for j in range(i,len(x))),default=0)
 assert ns[name](x)==expected,(x,expected)
print(len(cases),'tests passed')
