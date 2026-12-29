import string,pylab

fid = file('forcemoment.dat','r')
lines = fid.readlines()
fid.close()

lines = map(string.split, lines)
lines = map( lambda x : map(float,x), lines)
print lines

def col(l,c):
    return map( lambda x:x[c], l)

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
