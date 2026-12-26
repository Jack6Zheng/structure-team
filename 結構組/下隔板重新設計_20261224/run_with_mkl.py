import sys, os, glob
c = [p for b in {sys.prefix, *sys.path} for p in glob.glob(os.path.join(b, '**', 'mkl_rt*.dll'), recursive=True)]
os.environ['PYPARDISO_MKL_RT'] = c[0]; os.add_dll_directory(os.path.dirname(c[0])); os.environ['PATH'] = os.path.dirname(c[0])+os.pathsep+os.environ['PATH']; sys.argv = sys.argv[1:]; exec(compile(open(sys.argv[0], encoding='utf-8').read(), sys.argv[0], 'exec'))
