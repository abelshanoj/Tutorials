class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next

    def __repr__(self):
        nodes = []
        curr = self
        while curr:
            nodes.append(str(curr.val))
            curr = curr.next
        return " -> ".join(nodes) + " -> None"

def list_to_ll(values):
    if not values:
        return None

    head = ListNode(values[0])
    curr = head

    for val in values[1:]:
        curr.next = ListNode(val)
        curr = curr.next

    return head

def reverse_list(l):
    prev=l
    curr=prev.next
    prev.next=None
    while curr!=None:
        temp=curr.next
        curr.next=prev
        prev=curr
        curr=temp
    return prev
l1 = [2,4,9]
l2 = [5,6,4,9]

l1=list_to_ll(l1)
l2=list_to_ll(l2)

l1=reverse_list(l1)
l2=reverse_list(l2)

i,j,carry=l1,l2,0
ans=ListNode(-1)
temp=ans
while i!=None or j!=None:
    val1=i.val if i != None else 0
    val2=j.val if j != None else 0
    s=(val1+val2+carry)%10
    new_node=ListNode(s)
    temp.next=new_node
    temp=new_node
    carry=(val1+val2+carry)//10
    if i:
        i=i.next
    if j:
        j=j.next
if carry:
    new_node=ListNode(carry)
    temp.next=new_node
    temp=new_node
print(ans.next)
