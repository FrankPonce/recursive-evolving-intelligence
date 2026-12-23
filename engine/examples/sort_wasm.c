/* Demonstration only: a familiar insertion sort, NOT an invented algorithm.
   ABI: input/output at ptr, preserve the multiset and return len. */
int transform(unsigned char *ptr, int len) {
    for (int i=1;i<len;i++) {
        unsigned char key=ptr[i]; int j=i;
        while(j>0 && ptr[j-1]>key) {ptr[j]=ptr[j-1];j--;}
        ptr[j]=key;
    }
    return len;
}
