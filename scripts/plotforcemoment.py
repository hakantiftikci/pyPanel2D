import matplotlib.pyplot as pylab

with open('forcemoment.dat','r') as fid:
    lines = [list(map(float, line.split())) for line in fid if line.strip()]

print(lines)

def col(l,c):
    return [x[c] for x in l]

fx = col(lines,0)
fz = col(lines,1)
mom = col(lines,2)

##print col(lines,0)
##print col(lines,1)
##print col(lines,2)

pylab.figure()
pylab.plot(fx)
pylab.savefig('fx.png')

pylab.figure()
pylab.plot(fz)
pylab.savefig('fz.png')

pylab.figure()
pylab.plot(mom)
pylab.savefig('mom.png')
